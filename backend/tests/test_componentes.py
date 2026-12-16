"""Componentes reutilizables: Búsqueda, Validación, CRUD, Auditoría, Notificaciones y Reportería."""
import io
import time
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.database import SessionLocal
from app.shared.notifications import EnvioNotificacion, NotificationService, Canal
from app.shared.reporting import ArchivoReporte, ReporteProgramado, reportes
from app.shared.validation import (CantidadPositiva, ContextoValidacion, Correo, FechasOrdenadas, Obligatorio, Rango,
                                   Rfc, Validador)


# ----------------------------------------------------------------- Búsqueda avanzada (9.4)
def test_busqueda_filtros_orden_y_paginacion(client, h):
    r = client.get("/api/productos", params={"f": ["precio_venta:gt:1000", "categoria:eq:Redes"],
                                             "orden": "-precio_venta", "tamano": 2}, headers=h("ventas"))
    assert r.status_code == 200, r.text
    p = r.json()
    precios = [Decimal(e["precio_venta"]) for e in p["elementos"]]
    assert precios == sorted(precios, reverse=True) and all(x > 1000 for x in precios)
    assert p["tamano"] == 2 and p["total_elementos"] == 3 and p["total_paginas"] == 2


def test_busqueda_texto_libre_entre_y_en(client, h):
    r = client.get("/api/productos", params={"q": "esp32"}, headers=h("ventas")).json()
    assert [e["sku"] for e in r["elementos"]] == ["MOD-ESP32-WR"]
    r = client.get("/api/productos", params={"f": ["precio_venta:entre:100|200"]}, headers=h("ventas")).json()
    assert {e["sku"] for e in r["elementos"]} == {"MCU-ATM328P", "MOD-ESP32-WR"}
    r = client.get("/api/productos", params={"f": ["sku:en:UPS-1500VA|TEC-MEC-ES"]}, headers=h("ventas")).json()
    assert r["total_elementos"] == 2


def test_busqueda_tamano_maximo_y_campos_permitidos(client, h):
    assert client.get("/api/productos?tamano=500", headers=h("ventas")).json()["tamano"] == 100
    r = client.get("/api/productos?f=costo_promedio:gt:1", headers=h("ventas"))
    assert r.status_code == 400 and r.json()["errores"][0]["codigo"] == "CAMPO_NO_PERMITIDO"
    r = client.get("/api/productos?f=sku:like:x", headers=h("ventas"))
    assert r.status_code == 400 and r.json()["errores"][0]["codigo"] == "OPERADOR_INVALIDO"
    # Un intento de inyección se trata como un valor literal
    r = client.get("/api/productos", params={"f": "sku:eq:x' OR '1'='1"}, headers=h("ventas"))
    assert r.status_code == 200 and r.json()["total_elementos"] == 0


# ----------------------------------------------------------------- Validación (9.8)
def test_reglas_de_formato():
    v = Validador(Obligatorio("nombre"), Rfc("rfc"), Correo("correo"), CantidadPositiva("cantidad"),
                  Rango("descuento", Decimal("0"), Decimal("0.15")), FechasOrdenadas("inicio", "fin"))
    r = v.validar({"nombre": " ", "rfc": "123", "correo": "sin-arroba", "cantidad": 0, "descuento": Decimal("0.5"),
                   "inicio": 5, "fin": 1}, ContextoValidacion())
    assert not r.valido
    assert {e.codigo for e in r.errores} == {"OBLIGATORIO", "RFC_INVALIDO", "CORREO_INVALIDO", "RANGO_MINIMO",
                                             "RANGO_MAXIMO", "FECHAS_INVALIDAS"}


def test_validacion_devuelve_todos_los_errores_http_400(client, h):
    r = client.post("/api/productos", json={"sku": "mcu-atm328p", "nombre": "X", "categoria": "",
                                            "precio_venta": 10}, headers=h("almacen"))
    assert r.status_code == 400
    por_campo = {e["campo"]: e["codigo"] for e in r.json()["errores"]}
    assert por_campo["sku"] == "SKU_DUPLICADO"  # sin importar mayúsculas
    assert por_campo["categoria"] == "OBLIGATORIO"
    assert por_campo["nombre"] == "LONGITUD_MINIMA"
    r = client.post("/api/productos", json={"sku": "X1"}, headers=h("almacen"))
    assert r.status_code == 400 and all({"campo", "codigo", "mensaje"} <= e.keys() for e in r.json()["errores"])


# ----------------------------------------------------------------- CRUD + Auditoría (9.9, 9.6)
def test_crud_completo_con_version_y_borrado_logico(client, h):
    cab = h("almacen")
    r = client.post("/api/productos", json={"sku": "led-5mm-rojo", "nombre": "LED 5 mm rojo (100 pzas)",
                                            "categoria": "Optoelectrónica", "precio_venta": "35.50",
                                            "stock_minimo": 10}, headers=cab)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["sku"] == "LED-5MM-ROJO" and p["version"] == 1

    datos = {k: p[k] for k in ("sku", "nombre", "descripcion", "categoria", "unidad", "precio_venta", "stock_minimo",
                               "proveedor_id")}
    r = client.put(f"/api/productos/{p['id']}", json={**datos, "precio_venta": "39.90", "version": 1}, headers=cab)
    assert r.status_code == 200 and r.json()["version"] == 2
    # Otro usuario con la versión vieja → conflicto
    r = client.put(f"/api/productos/{p['id']}", json={**datos, "nombre": "Cambio tardío", "version": 1}, headers=cab)
    assert r.status_code == 409

    assert client.delete(f"/api/productos/{p['id']}", headers=h("ventas")).status_code == 403
    assert client.delete(f"/api/productos/{p['id']}", headers=cab).status_code == 204
    lista = client.get("/api/productos?q=LED-5MM", headers=cab).json()
    assert lista["total_elementos"] == 0
    assert client.get(f"/api/productos/{p['id']}", headers=cab).json()["activo"] is False  # se conserva

    historial = client.get(f"/api/auditoria/Producto/{p['id']}", headers=h("director")).json()
    assert [x["accion"] for x in historial] == ["CREAR", "ACTUALIZAR", "ELIMINAR"]
    assert historial[1]["valor_anterior"]["precio_venta"] == "35.50"
    assert historial[1]["valor_nuevo"]["precio_venta"] == "39.90"
    assert historial[0]["usuario"] == "almacen"


def test_bitacora_es_solo_insercion():
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("DELETE FROM registro_auditoria WHERE id = 1"))
        db.rollback()


def test_auditoria_en_misma_transaccion():
    """Si la operación se revierte, su registro de auditoría también desaparece."""
    from app.shared.audit import auditoria
    with SessionLocal() as db:
        antes = db.scalar(text("SELECT count(*) FROM registro_auditoria"))
        auditoria.registrar(db, "CREAR", "Prueba", 1, None, {"x": 1})
        db.flush()
        db.rollback()
        assert db.scalar(text("SELECT count(*) FROM registro_auditoria")) == antes


def test_auditoria_busqueda(client, h):
    r = client.get("/api/auditoria", params={"f": ["accion:eq:LOGIN", "usuario_nombre:eq:ventas"]},
                   headers=h("director")).json()
    assert r["total_elementos"] >= 1 and all(e["accion"] == "LOGIN" for e in r["elementos"])


# ----------------------------------------------------------------- Notificaciones (9.7)
def test_notificaciones_en_la_aplicacion(client, h):
    cab = h("almacen")
    lista = client.get("/api/notificaciones?solo_no_leidas=true", headers=cab).json()
    assert any(n["evento"] == "orden_compra_aprobada" for n in lista)
    n = lista[0]
    assert client.post(f"/api/notificaciones/{n['id']}/leida", headers=cab).status_code == 204
    assert n["id"] not in {x["id"] for x in client.get("/api/notificaciones?solo_no_leidas=true", headers=cab).json()}


class CanalQueFalla(Canal):
    def enviar(self, destino, asunto, cuerpo):
        raise ConnectionError("servidor SMTP no disponible")


def test_cola_de_envios_reintenta_hasta_3_veces():
    servicio = NotificationService()
    with SessionLocal() as db:
        servicio.notificar(db, "stock_bajo", ["rol:Almacen"], {"sku": "T-1"}, canales=["email"])
        db.commit()
        envio = db.scalar(select(EnvioNotificacion).order_by(EnvioNotificacion.id.desc()).limit(1))
        db.execute(text("UPDATE envio_notificacion SET estado = 'ENVIADO' WHERE id <> :i AND estado = 'PENDIENTE'"),
                   {"i": envio.id})
        db.commit()
        servicio.canales["email"] = CanalQueFalla()
        for intento in range(1, 4):
            db.execute(text("UPDATE envio_notificacion SET proximo_intento = now() WHERE id = :i"), {"i": envio.id})
            db.commit()
            servicio.procesar_pendientes(db)
            db.refresh(envio)
            assert envio.intentos == intento
        assert envio.estado == "FALLIDO" and "SMTP" in envio.ultimo_error


def test_cola_envia_en_modo_simulado():
    with SessionLocal() as db:
        db.execute(text("UPDATE envio_notificacion SET estado='PENDIENTE', intentos=0, proximo_intento=now() "
                        "WHERE estado = 'FALLIDO'"))
        db.commit()
        enviados = NotificationService().procesar_pendientes(db)
        assert enviados >= 1
        assert db.scalar(text("SELECT count(*) FROM envio_notificacion WHERE estado = 'ENVIADO'")) >= 1


# ----------------------------------------------------------------- Reportería (9.5)
def test_catalogo_de_reportes_depende_del_rol(client, h):
    ids_rrhh = {r["id"] for r in client.get("/api/reportes", headers=h("rrhh")).json()}
    ids_ger = {r["id"] for r in client.get("/api/reportes", headers=h("gerente")).json()}
    assert ids_rrhh == {"asistencia", "vacaciones"}
    assert {"ventas_por_periodo", "balanza_comprobacion", "asistencia"} <= ids_ger
    assert client.get("/api/reportes/balanza_comprobacion", headers=h("rrhh")).status_code == 403


def test_reporte_json_con_totales_y_filtros(client, h):
    r = client.get("/api/reportes/existencias", params={"f": "categoria:eq:Redes"}, headers=h("almacen"))
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos["filas"] and all(f["categoria"] == "Redes" for f in datos["filas"])
    assert Decimal(datos["totales"]["valor"]) == sum(Decimal(f["valor"]) for f in datos["filas"])


def test_balanza_cuadra(client, h):
    datos = client.get("/api/reportes/balanza_comprobacion?fecha_inicio=2020-01-01", headers=h("contador")).json()
    assert datos["totales"]["cargos"] == datos["totales"]["abonos"]


@pytest.mark.parametrize("formato,firma", [("csv", b"\xef\xbb\xbf"), ("pdf", b"%PDF"), ("xlsx", b"PK")])
def test_exportaciones(client, h, formato, firma):
    r = client.get(f"/api/reportes/ventas_por_periodo?formato={formato}&agrupacion=week", headers=h("gerente"))
    assert r.status_code == 200, r.text
    assert r.content.startswith(firma)
    assert "attachment" in r.headers["content-disposition"]
    if formato == "xlsx":
        hoja = load_workbook(io.BytesIO(r.content)).active
        assert hoja["A1"].value == "Ventas por periodo"


def test_parametro_invalido(client, h):
    r = client.get("/api/reportes/ventas_por_periodo?agrupacion=anio", headers=h("gerente"))
    assert r.status_code == 400 and r.json()["errores"][0]["campo"] == "agrupacion"


def test_reporte_lento_pasa_a_segundo_plano(client, h, monkeypatch):
    import dataclasses

    import app.shared.reporting as modulo
    monkeypatch.setattr(modulo, "settings", dataclasses.replace(modulo.settings, reporte_umbral_segundos=0.0))
    original = reportes._trabajo

    def lento(*a, **k):
        time.sleep(0.3)
        return original(*a, **k)

    monkeypatch.setattr(reportes, "_trabajo", lento)
    r = client.get("/api/reportes/existencias?formato=pdf", headers=h("almacen"))
    assert r.status_code == 202, r.text
    archivo_id = r.json()["archivo_id"]
    for _ in range(50):
        r = client.get(f"/api/reportes/archivos/{archivo_id}", headers=h("almacen"))
        if r.status_code == 200:
            break
        time.sleep(0.1)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    avisos = client.get("/api/notificaciones", headers=h("almacen")).json()
    assert any(n["evento"] == "reporte_listo" for n in avisos)


def test_reportes_programados(client, h):
    r = client.post("/api/reportes/programados", json={"reporte_id": "ventas_por_cliente", "frecuencia": "SEMANAL",
                                                       "formato": "xlsx"}, headers=h("gerente"))
    assert r.status_code == 201, r.text
    with SessionLocal() as db:
        db.execute(text("UPDATE reporte_programado SET proximo_envio = now() - interval '1 minute'"))
        db.commit()
        assert reportes.ejecutar_programados(db) == 1
        archivo = db.scalar(select(ArchivoReporte).order_by(ArchivoReporte.id.desc()).limit(1))
        assert archivo.estado == "LISTO" and archivo.formato == "xlsx"
        prog = db.scalar(select(ReporteProgramado))
        assert prog.proximo_envio.timestamp() > time.time()


def test_programacion_rechaza_destinatarios_invalidos(client, h):
    for malo in ("usuario:abc", "rol:NoExiste", "cualquier-cosa", 999999):
        r = client.post("/api/reportes/programados", json={"reporte_id": "ventas_por_cliente", "frecuencia": "DIARIA",
                                                           "destinatarios": [malo]}, headers=h("gerente"))
        assert r.status_code == 400, (malo, r.text)
        assert r.json()["errores"][0]["campo"] == "destinatarios[0]"


def test_programacion_defectuosa_no_detiene_la_cola(client, h):
    """Una programación con destinatarios corruptos en la BD no impide ejecutar las demás."""
    r = client.post("/api/reportes/programados", json={"reporte_id": "ventas_por_cliente", "frecuencia": "DIARIA",
                                                       "formato": "csv"}, headers=h("gerente"))
    assert r.status_code == 201, r.text
    buena = r.json()["id"]
    with SessionLocal() as db:
        db.execute(text("UPDATE reporte_programado SET activo = false WHERE id <> :id"), {"id": buena})
        mala = ReporteProgramado(reporte_id="no_existe", parametros={}, formato="csv", frecuencia="DIARIA",
                                 destinatarios=["usuario:abc"], proximo_envio=text("now() - interval '1 minute'"))
        db.add(mala)
        db.execute(text("UPDATE reporte_programado SET proximo_envio = now() - interval '1 minute' WHERE id = :id"),
                   {"id": buena})
        db.commit()
        assert reportes.ejecutar_programados(db) == 2
        for prog in db.scalars(select(ReporteProgramado).where(ReporteProgramado.id.in_([buena, mala.id]))):
            assert prog.proximo_envio.timestamp() > time.time()  # ninguna queda atascada
        mala.activo = False
        db.commit()


def test_destinatarios_de_programacion_descargan_el_reporte(client, h):
    r = client.post("/api/reportes/programados", json={"reporte_id": "ventas_por_cliente", "frecuencia": "DIARIA",
                                                       "formato": "csv", "destinatarios": ["rol:Ventas"]},
                    headers=h("gerente"))
    assert r.status_code == 201, r.text
    with SessionLocal() as db:
        db.execute(text("UPDATE reporte_programado SET activo = false WHERE id <> :id"), {"id": r.json()["id"]})
        db.execute(text("UPDATE reporte_programado SET proximo_envio = now() - interval '1 minute' WHERE id = :id"),
                   {"id": r.json()["id"]})
        db.commit()
        assert reportes.ejecutar_programados(db) == 1
    archivos = client.get("/api/reportes/archivos", headers=h("ventas")).json()
    assert archivos and archivos[0]["estado"] == "LISTO"
    d = client.get(f"/api/reportes/archivos/{archivos[0]['id']}", headers=h("ventas"))
    assert d.status_code == 200 and d.headers["content-type"].startswith("text/csv")
    avisos = client.get("/api/notificaciones", headers=h("ventas")).json()
    assert any(n["evento"] == "reporte_listo" and f"archivo={archivos[0]['id']}" in (n["enlace"] or "")
               for n in avisos)
