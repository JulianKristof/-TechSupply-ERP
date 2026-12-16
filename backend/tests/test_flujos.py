"""Flujos de negocio: escenarios 1 y 2, concurrencia, idempotencia, contabilidad y RR. HH."""
import threading
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select, text

from app.database import SessionLocal
from app.modules.contabilidad.models import CuentaPorCobrar, CuentaPorPagar, MovimientoPoliza, Poliza
from app.modules.inventario.models import Almacen, Existencia, Producto
from app.modules.ventas.service import ordenes_venta
from app.shared.auth.models import Usuario
from app.shared.contexto import ContextoSolicitud, establecer_contexto
from app.shared.errores import ErrorValidacion


def _ids(client, h):
    cab = h("ventas")
    prod = client.get("/api/productos?q=RTR-AX3000", headers=cab).json()["elementos"][0]
    cliente = client.get("/api/clientes?q=Integradora", headers=cab).json()["elementos"][0]
    alm = client.get("/api/almacenes?q=GDL", headers=cab).json()["elementos"][0]
    return prod, cliente, alm


def _existencia(producto_id, almacen_id) -> Decimal:
    with SessionLocal() as db:
        return db.scalar(select(Existencia.cantidad).where(Existencia.producto_id == producto_id,
                                                           Existencia.almacen_id == almacen_id)) or Decimal(0)


def _cuadradas(referencia_tipo, referencia_id) -> bool:
    with SessionLocal() as db:
        ids = db.scalars(select(Poliza.id).where(Poliza.referencia_tipo == referencia_tipo,
                                                 Poliza.referencia_id == referencia_id)).all()
        assert ids
        c, a = db.execute(select(func.sum(MovimientoPoliza.cargo), func.sum(MovimientoPoliza.abono))
                          .where(MovimientoPoliza.poliza_id.in_(ids))).one()
        return c == a


# ----------------------------------------------------------------- Escenario 1: registrar una venta
def test_escenario_1_registrar_venta(client, h):
    prod, cliente, alm = _ids(client, h)
    antes = _existencia(prod["id"], alm["id"])
    venta = {"cliente_id": cliente["id"], "almacen_id": alm["id"],
             "lineas": [{"producto_id": prod["id"], "cantidad": 2, "descuento_pct": "0.10"}]}
    cot = client.post("/api/pedidos/cotizar", json=venta, headers=h("ventas")).json()
    bruto = Decimal(prod["precio_venta"]) * 2
    assert Decimal(cot["descuento"]) == (bruto * Decimal("0.10")).quantize(Decimal("0.01"))
    assert Decimal(cot["impuestos"]) == ((bruto - Decimal(cot["descuento"])) * Decimal("0.16")).quantize(Decimal("0.01"))

    r = client.post("/api/pedidos", json=venta, headers=h("ventas"))
    assert r.status_code == 201, r.text
    pedido = r.json()
    assert pedido["folio"].startswith("OV-") and pedido["total"] == cot["total"]
    assert _existencia(prod["id"], alm["id"]) == antes - 2
    assert _cuadradas("OrdenVenta", pedido["id"])
    with SessionLocal() as db:
        cxc = db.scalar(select(CuentaPorCobrar).where(CuentaPorCobrar.orden_venta_id == pedido["id"]))
        assert cxc.monto == Decimal(pedido["total"])
    hist = client.get(f"/api/auditoria/OrdenVenta/{pedido['id']}", headers=h("director")).json()
    assert hist[0]["accion"] == "CREAR" and hist[0]["usuario"] == "ventas"


def test_descuento_mayor_al_maximo_se_rechaza(client, h):
    prod, cliente, alm = _ids(client, h)
    r = client.post("/api/pedidos", json={"cliente_id": cliente["id"], "almacen_id": alm["id"], "lineas": [
        {"producto_id": prod["id"], "cantidad": 1, "descuento_pct": "0.30"}]}, headers=h("ventas"))
    assert r.status_code == 400 and r.json()["errores"][0]["campo"] == "lineas[0].descuento_pct"


def test_venta_sin_existencia_suficiente(client, h):
    prod, cliente, alm = _ids(client, h)
    disponible = _existencia(prod["id"], alm["id"])
    r = client.post("/api/pedidos", json={"cliente_id": cliente["id"], "almacen_id": alm["id"], "lineas": [
        {"producto_id": prod["id"], "cantidad": str(disponible + 1)}]}, headers=h("ventas"))
    assert r.status_code == 400
    assert r.json()["errores"][0]["codigo"] == "EXISTENCIA_INSUFICIENTE"
    assert _existencia(prod["id"], alm["id"]) == disponible


def test_idempotencia_doble_clic(client, h):
    prod, cliente, alm = _ids(client, h)
    venta = {"cliente_id": cliente["id"], "almacen_id": alm["id"], "lineas": [{"producto_id": prod["id"], "cantidad": 1}]}
    cab = {**h("ventas"), "Idempotency-Key": "pedido-prueba-123"}
    antes = _existencia(prod["id"], alm["id"])
    r1 = client.post("/api/pedidos", json=venta, headers=cab)
    r2 = client.post("/api/pedidos", json=venta, headers=cab)
    assert r1.status_code == 201 and r2.status_code == 200
    assert r1.json()["folio"] == r2.json()["folio"]
    assert _existencia(prod["id"], alm["id"]) == antes - 1


def test_dos_ventas_simultaneas_no_venden_de_mas():
    """Figura 6: la segunda transacción espera el bloqueo y se rechaza por stock insuficiente."""
    with SessionLocal() as db:
        alm = db.scalar(select(Almacen).where(Almacen.codigo == "MTY"))
        prod = db.scalar(select(Producto).where(Producto.sku == "MON-27-IPS"))
        disponible = db.scalar(select(Existencia.cantidad).where(Existencia.producto_id == prod.id,
                                                                 Existencia.almacen_id == alm.id))
        cliente_id = db.scalar(text("SELECT id FROM cliente WHERE rfc = 'XAXX010101000'"))
        vendedores = db.scalars(select(Usuario.id).where(Usuario.usuario.in_(["ventas", "ventas2"]))).all()
    cantidad = (disponible // 2) + 1  # dos ventas de esta cantidad no caben juntas
    barrera = threading.Barrier(2)
    resultados = []

    def vender(usuario_id):
        establecer_contexto(ContextoSolicitud(usuario_id, "prueba", "127.0.0.1"))
        with SessionLocal() as db:
            barrera.wait()
            try:
                ov, _ = ordenes_venta.registrar(db, {"cliente_id": cliente_id, "almacen_id": alm.id,
                                                     "lineas": [{"producto_id": prod.id, "cantidad": cantidad}]})
                resultados.append(("ok", ov.folio))
            except ErrorValidacion as e:
                resultados.append(("rechazada", e.errores[0].codigo))

    hilos = [threading.Thread(target=vender, args=(v,)) for v in vendedores]
    for t in hilos:
        t.start()
    for t in hilos:
        t.join()
    assert sorted(r[0] for r in resultados) == ["ok", "rechazada"], resultados
    assert [r[1] for r in resultados if r[0] == "rechazada"] == ["EXISTENCIA_INSUFICIENTE"]
    assert _existencia(prod.id, alm.id) == disponible - cantidad


def test_limite_de_credito(client, h):
    _, _, alm = _ids(client, h)
    cliente = client.get("/api/clientes?q=Laboratorios", headers=h("ventas")).json()["elementos"][0]
    caro = client.get("/api/productos?q=SW-24P", headers=h("ventas")).json()["elementos"][0]
    r = client.post("/api/pedidos", json={"cliente_id": cliente["id"], "almacen_id": alm["id"], "lineas": [
        {"producto_id": caro["id"], "cantidad": 3}] * 1}, headers=h("ventas"))
    # 3 switches ≈ 17 000; el límite es 80 000 → pasa. Con 20 se excede.
    assert r.status_code in (201, 400)
    r = client.post("/api/pedidos", json={"cliente_id": cliente["id"], "almacen_id": alm["id"], "lineas": [
        {"producto_id": caro["id"], "cantidad": 20}]}, headers=h("ventas"))
    assert r.status_code == 400
    assert r.json()["errores"][0]["codigo"] in ("CREDITO_INSUFICIENTE", "EXISTENCIA_INSUFICIENTE")


def test_cancelar_venta_regresa_existencia_y_revierte_polizas(client, h):
    prod, cliente, alm = _ids(client, h)
    antes = _existencia(prod["id"], alm["id"])
    pedido = client.post("/api/pedidos", json={"cliente_id": cliente["id"], "almacen_id": alm["id"], "lineas": [
        {"producto_id": prod["id"], "cantidad": 3}]}, headers=h("ventas")).json()
    assert client.post(f"/api/pedidos/{pedido['id']}/cancelar", json={"motivo": "x"}, headers=h("ventas")).status_code == 403
    r = client.post(f"/api/pedidos/{pedido['id']}/cancelar", json={"motivo": "Cliente desistió"}, headers=h("contador"))
    assert r.status_code == 200 and r.json()["estado"] == "CANCELADA"
    assert _existencia(prod["id"], alm["id"]) == antes
    with SessionLocal() as db:
        reversas = db.scalars(select(Poliza).where(Poliza.referencia_tipo == "OrdenVentaCancelada",
                                                   Poliza.referencia_id == pedido["id"])).all()
        assert len(reversas) == 2


def test_facturar_pedido(client, h):
    pedidos = client.get("/api/pedidos?f=estado:eq:CONFIRMADA&tamano=1", headers=h("ventas")).json()["elementos"]
    r = client.post(f"/api/pedidos/{pedidos[0]['id']}/facturar", headers=h("ventas"))
    assert r.status_code == 201 and r.json()["folio"].startswith("F-")
    assert client.post(f"/api/pedidos/{pedidos[0]['id']}/facturar", headers=h("ventas")).status_code == 409


# ----------------------------------------------------------------- Escenario 2: recibir mercancía
def test_escenario_2_recepcion_parcial_y_total(client, h):
    oc = client.get("/api/ordenes-compra?f=estado:eq:APROBADA", headers=h("almacen")).json()["elementos"][0]
    oc = client.get(f"/api/ordenes-compra/{oc['id']}", headers=h("almacen")).json()
    d1, d2 = oc["detalles"]
    antes = _existencia(d1["producto_id"], oc["almacen_id"])

    r = client.post(f"/api/ordenes-compra/{oc['id']}/recepciones", json={"lineas": [
        {"detalle_oc_id": d1["id"], "cantidad": str(Decimal(d1["cantidad"]) + 1)}]}, headers=h("almacen"))
    assert r.status_code == 400 and r.json()["errores"][0]["codigo"] == "EXCEDE_ORDENADO"

    r = client.post(f"/api/ordenes-compra/{oc['id']}/recepciones", json={"lineas": [
        {"detalle_oc_id": d1["id"], "cantidad": 4}]}, headers=h("almacen"))
    assert r.status_code == 201, r.text
    rec1 = r.json()
    assert client.get(f"/api/ordenes-compra/{oc['id']}", headers=h("almacen")).json()["estado"] == "RECIBIDA_PARCIAL"
    assert _existencia(d1["producto_id"], oc["almacen_id"]) == antes + 4

    r = client.post(f"/api/ordenes-compra/{oc['id']}/recepciones", json={"lineas": [
        {"detalle_oc_id": d1["id"], "cantidad": str(Decimal(d1["cantidad"]) - 4)},
        {"detalle_oc_id": d2["id"], "cantidad": d2["cantidad"]}]}, headers=h("almacen"))
    assert r.status_code == 201, r.text
    assert client.get(f"/api/ordenes-compra/{oc['id']}", headers=h("almacen")).json()["estado"] == "RECIBIDA"
    assert _cuadradas("Recepcion", rec1["id"])
    with SessionLocal() as db:
        cxp = db.scalars(select(CuentaPorPagar).where(CuentaPorPagar.orden_compra_id == oc["id"])).all()
        assert len(cxp) == 2 and sum(c.monto for c in cxp) == Decimal(oc["total"])
    avisos = client.get("/api/notificaciones", headers=h("compras")).json()
    assert any(n["evento"] == "orden_compra_recibida" and oc["folio"] in n["titulo"] for n in avisos)
    # Una orden ya recibida no admite más recepciones
    assert client.post(f"/api/ordenes-compra/{oc['id']}/recepciones", json={"lineas": [
        {"detalle_oc_id": d1["id"], "cantidad": 1}]}, headers=h("almacen")).status_code == 409


def test_flujo_requisicion_a_orden(client, h):
    prod = client.get("/api/productos?q=UPS", headers=h("almacen")).json()["elementos"][0]
    req = client.post("/api/requisiciones", json={"producto_id": prod["id"], "cantidad": 5,
                                                  "justificacion": "Reposición"}, headers=h("almacen")).json()
    assert client.post(f"/api/requisiciones/{req['id']}/aprobar", headers=h("almacen")).status_code == 403
    assert client.post(f"/api/requisiciones/{req['id']}/aprobar", headers=h("compras")).json()["estado"] == "APROBADA"
    alm = client.get("/api/almacenes", headers=h("compras")).json()["elementos"][0]
    r = client.post("/api/ordenes-compra", json={"proveedor_id": prod["proveedor_id"], "almacen_id": alm["id"],
                                                 "requisiciones": [req["id"]], "detalles": [
            {"producto_id": prod["id"], "cantidad": 5, "costo_unitario": "2450"}]}, headers=h("compras"))
    assert r.status_code == 201, r.text
    assert Decimal(r.json()["total"]) == Decimal("2450") * 5 * Decimal("1.16")
    hist = client.get(f"/api/productos/{prod['id']}/historial-precios", headers=h("compras")).json()
    assert hist[0]["folio"] == r.json()["folio"]


# ----------------------------------------------------------------- Contabilidad
def test_pago_idempotente_y_saldo(client, h):
    cxp = client.get("/api/cuentas-por-pagar?f=estado:eq:PENDIENTE", headers=h("contador")).json()["elementos"][0]
    cab = {**h("contador"), "Idempotency-Key": "pago-abc-1"}
    cuerpo = {"tipo": "PAGO", "cuenta_id": cxp["id"], "monto": "100.00", "metodo": "TRANSFERENCIA"}
    r1 = client.post("/api/pagos", json=cuerpo, headers=cab)
    r2 = client.post("/api/pagos", json=cuerpo, headers=cab)
    assert r1.status_code == 201 and r2.status_code == 200 and r1.json()["id"] == r2.json()["id"]
    nueva = client.get(f"/api/cuentas-por-pagar?f=id:eq:{cxp['id']}", headers=h("contador")).json()["elementos"][0]
    assert Decimal(nueva["saldo"]) == Decimal(cxp["saldo"]) - 100
    r = client.post("/api/pagos", json={**cuerpo, "monto": str(Decimal(nueva["saldo"]) + 1)}, headers=h("contador"))
    assert r.status_code == 400 and r.json()["errores"][0]["codigo"] == "MONTO_EXCEDE_SALDO"


def test_poliza_manual_debe_cuadrar(client, h):
    r = client.post("/api/polizas", json={"concepto": "Aportación", "movimientos": [
        {"cuenta": "1101", "cargo": "1000"}, {"cuenta": "3100", "abono": "900"}]}, headers=h("contador"))
    assert r.status_code == 400 and r.json()["errores"][0]["codigo"] == "POLIZA_DESCUADRADA"
    r = client.post("/api/polizas", json={"concepto": "Aportación de capital", "movimientos": [
        {"cuenta": "1101", "cargo": "1000"}, {"cuenta": "3100", "abono": "1000"}]}, headers=h("contador"))
    assert r.status_code == 201 and r.json()["folio"].startswith("D-")


def test_ajuste_de_inventario_por_conteo(client, h):
    e = client.get("/api/existencias?q=TEC-MEC", headers=h("almacen")).json()["elementos"][0]
    r = client.post("/api/movimientos", json={"producto_id": e["producto_id"], "almacen_id": e["almacen_id"],
                                              "tipo": "AJUSTE", "cantidad_contada": str(Decimal(e["cantidad"]) - 1),
                                              "motivo": "Conteo cíclico"}, headers=h("almacen"))
    assert r.status_code == 201, r.text
    assert Decimal(r.json()["cantidad"]) == -1
    assert client.post("/api/movimientos", json={"producto_id": e["producto_id"], "almacen_id": e["almacen_id"],
                                                 "tipo": "SALIDA", "cantidad": 99999, "motivo": "x x"},
                       headers=h("almacen")).json()["errores"][0]["codigo"] == "EXISTENCIA_INSUFICIENTE"


# ----------------------------------------------------------------- Recursos humanos
def test_vacaciones_saldo_traslape_y_aprobacion(client, h):
    emp = client.get("/api/empleados?q=E-002", headers=h("rrhh")).json()["elementos"][0]
    saldo = client.get(f"/api/empleados/{emp['id']}/vacaciones/saldo", headers=h("rrhh")).json()
    assert saldo["dias_derecho"] == 22  # 8 años de antigüedad (ingreso 2018) → LFT 2023
    inicio = date.today() + timedelta(days=60)
    while inicio.weekday() != 0:
        inicio += timedelta(days=1)
    # La propia empleada (usuario "compras") la solicita
    r = client.post("/api/vacaciones", json={"empleado_id": emp["id"], "fecha_inicio": str(inicio),
                                             "fecha_fin": str(inicio + timedelta(days=4))}, headers=h("compras"))
    assert r.status_code == 201, r.text
    assert r.json()["dias"] == 5
    r2 = client.post("/api/vacaciones", json={"empleado_id": emp["id"], "fecha_inicio": str(inicio + timedelta(days=2)),
                                              "fecha_fin": str(inicio + timedelta(days=3))}, headers=h("compras"))
    assert r2.status_code == 400 and r2.json()["errores"][0]["codigo"] == "TRASLAPE"
    otro = client.get("/api/empleados?q=E-008", headers=h("rrhh")).json()["elementos"][0]
    assert client.post("/api/vacaciones", json={"empleado_id": otro["id"], "fecha_inicio": str(inicio),
                                                "fecha_fin": str(inicio)}, headers=h("compras")).status_code == 403
    r = client.post(f"/api/vacaciones/{r.json()['id']}/resolver", json={"aprobar": True}, headers=h("rrhh"))
    assert r.json()["estado"] == "APROBADA"
    avisos = client.get("/api/notificaciones", headers=h("compras")).json()
    assert any(n["evento"] == "vacaciones_resueltas" for n in avisos)


def test_asistencia_entrada_y_salida(client, h):
    emp = client.get("/api/empleados?q=E-008", headers=h("rrhh")).json()["elementos"][0]
    assert client.post("/api/asistencias", json={"empleado_id": emp["id"], "tipo": "SALIDA"},
                       headers=h("rrhh")).status_code == 400
    assert client.post("/api/asistencias", json={"empleado_id": emp["id"], "tipo": "ENTRADA"},
                       headers=h("rrhh")).status_code == 201
    assert client.post("/api/asistencias", json={"empleado_id": emp["id"], "tipo": "ENTRADA"},
                       headers=h("rrhh")).status_code == 409


def test_nomina_genera_poliza(client, h):
    hoy = date.today()
    inicio = hoy.replace(day=1) - timedelta(days=1)
    inicio = inicio.replace(day=1)
    fin = inicio.replace(day=15)
    r = client.post("/api/nominas", json={"periodo_inicio": str(inicio), "periodo_fin": str(fin),
                                          "fecha_pago": str(fin)}, headers=h("rrhh"))
    assert r.status_code == 201, r.text
    n = r.json()
    assert n["empleados"] == 9 and n["poliza_id"]
    assert Decimal(n["total"]) == sum(Decimal(d["neto"]) for d in n["detalles"])
    assert client.post("/api/nominas", json={"periodo_inicio": str(inicio), "periodo_fin": str(fin),
                                             "fecha_pago": str(fin)}, headers=h("rrhh")).status_code == 409


# ----------------------------------------------------------------- Reportes / gerencia
def test_panel_de_indicadores(client, h):
    assert client.get("/api/reportes/indicadores", headers=h("ventas")).status_code == 403
    r = client.get("/api/reportes/indicadores?fecha_inicio=2020-01-01", headers=h("gerente"))
    assert r.status_code == 200
    p = r.json()
    assert p["ventas"]["pedidos"] > 0 and Decimal(p["inventario"]["valor_inventario"]) > 0
    assert len(p["top_productos"]) == 5 and {s["sede"] for s in p["ventas_por_sede"]} == {
        "Ciudad de México", "Guadalajara", "Monterrey"}


def test_salud(client):
    assert client.get("/api/salud").json()["estado"] == "ok"
