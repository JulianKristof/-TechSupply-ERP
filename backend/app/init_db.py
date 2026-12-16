"""Crea el esquema y los datos base (roles, permisos, plantillas, catálogo de cuentas).

Uso:
    python -m app.init_db            # esquema + datos base + usuario administrador
    python -m app.init_db --demo     # además, datos de demostración (sedes, productos, operaciones)
    python -m app.init_db --reset    # BORRA todas las tablas y las vuelve a crear (solo desarrollo)
"""
from __future__ import annotations

import argparse
import os
import random
import secrets
from datetime import date, time, timedelta
from decimal import Decimal

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.modules.contabilidad.models import CuentaContable, CuentaPorCobrar, Poliza
from app.modules.contabilidad.service import CATALOGO_CUENTAS
from app.shared.auth import hash_contrasena
from app.shared.auth.models import Permiso, Rol, Usuario
from app.shared.contexto import ContextoSolicitud, establecer_contexto
from app.shared.notifications import PlantillaMensaje

ACCIONES = {
    "inventario": ["consultar", "crear", "editar", "eliminar", "movimientos"],
    "compras": ["consultar", "crear", "editar", "eliminar", "aprobar", "recibir", "requisitar"],
    "ventas": ["consultar", "crear", "editar", "eliminar", "cancelar", "facturar"],
    "contabilidad": ["consultar", "crear", "editar", "eliminar", "pagos"],
    "rrhh": ["consultar", "crear", "editar", "eliminar", "aprobar", "nomina"],
    "reportes": ["consultar", "dashboard", "programar", "administrar"],
    "auditoria": ["consultar"],
    "usuarios": ["consultar", "crear", "editar", "eliminar"],
}

ROLES = {
    "Administrador": ("Acceso total; gestiona usuarios y permisos y consulta la auditoría.", ["*"]),
    "Compras": ("Proveedores, requisiciones, órdenes de compra y su seguimiento.",
                ["compras.*", "inventario.consultar", "reportes.consultar", "reportes.programar"]),
    "Almacen": ("Existencias, movimientos, conteos y recepción de mercancía.",
                ["inventario.*", "compras.consultar", "compras.recibir", "compras.requisitar", "reportes.consultar"]),
    "Ventas": ("Clientes, pedidos, disponibilidad y facturación.",
               ["ventas.consultar", "ventas.crear", "ventas.editar", "ventas.facturar", "inventario.consultar",
                "reportes.consultar"]),
    "Contador": ("Pólizas, cuentas por pagar y cobrar, pagos y reportes financieros.",
                 ["contabilidad.*", "compras.consultar", "ventas.consultar", "ventas.cancelar", "ventas.facturar",
                  "inventario.consultar", "rrhh.consultar", "reportes.consultar", "reportes.dashboard",
                  "reportes.programar", "auditoria.consultar"]),
    "Gerencia": ("Consulta de todos los módulos, panel de indicadores y aprobaciones.",
                 ["*.consultar", "reportes.*", "compras.aprobar", "rrhh.aprobar", "ventas.cancelar"]),
    "RRHH": ("Empleados, asistencia, vacaciones y nómina.", ["rrhh.*", "reportes.consultar"]),
}

PLANTILLAS = [
    ("stock_bajo", "Stock bajo: {sku}",
     "La existencia de {producto} ({sku}) en {almacen} es {existencia}; el mínimo es {minimo}.", "app,email"),
    ("orden_compra_aprobada", "Orden de compra {folio} aprobada",
     "La orden {folio} a {proveedor} por ${total} fue aprobada y está pendiente de recibir.", "app,email"),
    ("orden_compra_recibida", "Orden de compra {folio} {estado}",
     "Se registró la recepción {recepcion}; la orden {folio} quedó {estado}.", "app,email"),
    ("pedido_confirmado", "Pedido {folio} confirmado", "Pedido {folio} de {cliente} por ${total}.", "app"),
    ("pago_por_vencer", "Pago próximo a vencer: {proveedor}",
     "La cuenta por pagar a {proveedor} por ${monto} vence el {vencimiento}.", "app,email"),
    ("solicitud_vacaciones", "Solicitud de vacaciones de {empleado}",
     "{empleado} solicita {dias} días hábiles del {inicio} al {fin}.", "app,email"),
    ("vacaciones_resueltas", "Vacaciones {estado}",
     "Su solicitud de vacaciones del {inicio} al {fin} fue {estado}.", "app,email"),
    ("reporte_listo", "Reporte «{reporte}» {estado}", "El reporte «{reporte}» está {estado}.", "app,email"),
    ("cuenta_bloqueada", "Cuenta bloqueada: {usuario}",
     "La cuenta {usuario} se bloqueó {minutos} minutos por intentos fallidos de inicio de sesión.", "app,email,sms"),
    ("requisicion_creada", "Nueva requisición {folio}", "Se solicitaron {cantidad} de {producto}.", "app"),
    ("requisicion_resuelta", "Requisición {folio} {estado}", "Su requisición {folio} fue {estado}.", "app"),
]


# Usuario de mayor rango (Director general, rol Administrador)
USUARIO_PRINCIPAL = "director"


def crear_base(db: Session, contrasena_admin: str | None = None) -> str | None:
    """Datos base idempotentes. Devuelve la contraseña generada del administrador, si se creó."""
    codigos = {"*"} | {f"{m}.*" for m in ACCIONES} | {"*.consultar"} | {
        f"{m}.{a}" for m, acciones in ACCIONES.items() for a in acciones}
    existentes = {p.codigo: p for p in db.scalars(select(Permiso))}
    for c in sorted(codigos - existentes.keys()):
        existentes[c] = Permiso(codigo=c, descripcion=c)
        db.add(existentes[c])
    db.flush()
    for nombre, (descripcion, permisos) in ROLES.items():
        rol = db.scalar(select(Rol).where(Rol.nombre == nombre))
        if rol is None:
            rol = Rol(nombre=nombre, descripcion=descripcion)
            db.add(rol)
        rol.permisos = [existentes[p] for p in permisos]
    for evento, asunto, cuerpo, canales in PLANTILLAS:
        if not db.scalar(select(PlantillaMensaje).where(PlantillaMensaje.evento == evento)):
            db.add(PlantillaMensaje(evento=evento, asunto=asunto, cuerpo=cuerpo, canales=canales))
    for codigo, nombre, tipo, naturaleza in CATALOGO_CUENTAS:
        if not db.scalar(select(CuentaContable).where(CuentaContable.codigo == codigo)):
            db.add(CuentaContable(codigo=codigo, nombre=nombre, tipo=tipo, naturaleza=naturaleza))
    db.flush()
    generada = None
    if not db.scalar(select(Usuario).where(Usuario.usuario == USUARIO_PRINCIPAL)):
        if not contrasena_admin:
            contrasena_admin = generada = secrets.token_urlsafe(9) + "7a"
        rol = db.scalar(select(Rol).where(Rol.nombre == "Administrador"))
        db.add(Usuario(usuario=USUARIO_PRINCIPAL, nombre="Samuel Maciel", correo="director@techsupply.local",
                       password_hash=hash_contrasena(contrasena_admin), rol_id=rol.id))
    db.commit()
    return generada


# ---------------------------------------------------------------------- demostración
def crear_demo(db: Session, contrasena: str) -> None:
    from app.modules.compras.service import ordenes_compra, proveedores, recepciones
    from app.modules.contabilidad.service import pagos
    from app.modules.inventario.models import Almacen
    from app.modules.inventario.service import almacenes, existencias, productos
    from app.modules.rrhh.models import Asistencia
    from app.modules.rrhh.service import empleados, vacaciones
    from app.modules.ventas.models import OrdenVenta
    from app.modules.ventas.service import clientes, ordenes_venta

    if db.scalar(select(Almacen.id).limit(1)):
        print("Los datos de demostración ya existen; se omiten.")
        return
    random.seed(2026)
    admin = db.scalar(select(Usuario).where(Usuario.usuario == USUARIO_PRINCIPAL))
    establecer_contexto(ContextoSolicitud(admin.id, admin.usuario, "127.0.0.1"))
    roles = {r.nombre: r for r in db.scalars(select(Rol))}

    usuarios = {}
    # Cadena de mando: Samuel (director) > Corona (gerente general) > Julian (compras), Patricia
    # (contabilidad), Mónica (RR. HH.), Jorge (almacén) > Diana y Óscar (ventas) > Arturo (auxiliar).
    for u, nombre, rol in [("gerente", "Corona", "Gerencia"), ("compras", "Julian", "Compras"),
                           ("contador", "Patricia Lozano", "Contador"), ("rrhh", "Mónica Fuentes", "RRHH"),
                           ("almacen", "Jorge Ramírez", "Almacen"), ("ventas", "Diana Torres", "Ventas"),
                           ("ventas2", "Óscar Herrera", "Ventas"), ("auxiliar", "Arturo", "Almacen")]:
        usuarios[u] = Usuario(usuario=u, nombre=nombre, correo=f"{u}@techsupply.local", rol_id=roles[rol].id,
                              password_hash=hash_contrasena(contrasena))
        db.add(usuarios[u])
    db.commit()

    alm = [almacenes.crear(db, d) for d in [
        {"codigo": "CDMX", "nombre": "Almacén central", "sede": "Ciudad de México", "direccion": "Av. Insurgentes 1200"},
        {"codigo": "GDL", "nombre": "Almacén occidente", "sede": "Guadalajara", "direccion": "Av. Vallarta 3400"},
        {"codigo": "MTY", "nombre": "Almacén norte", "sede": "Monterrey", "direccion": "Av. Constitución 800"},
    ]]
    prov = [proveedores.crear(db, d) for d in [
        {"rfc": "CEL010101AB1", "razon_social": "Componentes Electrónicos del Bajío", "contacto": "Ana Ruiz",
         "correo": "ventas@ceb.mx", "telefono": "4421234567", "dias_credito": 30},
        {"rfc": "DTI050505CD2", "razon_social": "Distribuidora TI Global", "contacto": "Luis Pérez",
         "correo": "pedidos@dtiglobal.mx", "telefono": "5551234567", "dias_credito": 45},
        {"rfc": "SRE100315EF3", "razon_social": "Suministros de Red Empresariales", "contacto": "Carla Gómez",
         "correo": "contacto@sre.mx", "telefono": "8187654321", "dias_credito": 15},
    ]]
    catalogo = [
        ("RES-10K-025", "Resistencia 10 kΩ 1/4 W (100 pzas)", "Componentes pasivos", "45.00", "25.00", 40, 0),
        ("CAP-100UF-25", "Capacitor electrolítico 100 µF 25 V (50 pzas)", "Componentes pasivos", "89.00", "52.00", 30, 0),
        ("MCU-ATM328P", "Microcontrolador ATmega328P", "Semiconductores", "120.00", "78.00", 50, 0),
        ("MOD-ESP32-WR", "Módulo ESP32-WROOM-32", "Semiconductores", "165.00", "105.00", 40, 0),
        ("SSD-NVME-1TB", "Unidad SSD NVMe 1 TB", "Almacenamiento", "1450.00", "1080.00", 15, 1),
        ("RAM-DDR4-16G", "Memoria RAM DDR4 16 GB 3200 MHz", "Memoria", "890.00", "640.00", 20, 1),
        ("SW-24P-GIGA", "Switch administrable 24 puertos Gigabit", "Redes", "4890.00", "3650.00", 5, 2),
        ("CAB-UTP-C6-305", "Bobina cable UTP Cat 6 305 m", "Redes", "2350.00", "1720.00", 6, 2),
        ("RTR-AX3000", "Router Wi-Fi 6 AX3000", "Redes", "1890.00", "1390.00", 8, 2),
        ("UPS-1500VA", "No-break 1500 VA", "Energía", "3290.00", "2450.00", 6, 1),
        ("MON-27-IPS", "Monitor 27\" IPS QHD", "Periféricos", "5290.00", "3980.00", 5, 1),
        ("TEC-MEC-ES", "Teclado mecánico español", "Periféricos", "990.00", "690.00", 10, 1),
    ]
    prods = []
    for sku, nombre, cat, precio, costo, minimo, p in catalogo:
        prods.append((productos.crear(db, {"sku": sku, "nombre": nombre, "categoria": cat,
                                           "precio_venta": Decimal(precio), "stock_minimo": Decimal(minimo),
                                           "proveedor_id": prov[p].id}), Decimal(costo), p))
    clis = [clientes.crear(db, d) for d in [
        {"rfc": "IMS880101AA1", "nombre": "Integradora de Sistemas del Norte", "correo": "compras@isn.mx",
         "limite_credito": Decimal("250000"), "dias_credito": 30},
        {"rfc": "TEC920202BB2", "nombre": "Tecnología Educativa de Occidente", "correo": "admin@teo.mx",
         "limite_credito": Decimal("120000"), "dias_credito": 15},
        {"rfc": "LAB990303CC3", "nombre": "Laboratorios Electrónicos Unidos", "correo": "pagos@leu.mx",
         "limite_credito": Decimal("80000"), "dias_credito": 30},
        {"rfc": "XAXX010101000", "nombre": "Público en general", "limite_credito": Decimal("0"), "dias_credito": 0},
        {"rfc": "MAKR850505QW1", "nombre": "Ricardo Maker Rodríguez", "correo": "rmaker@correo.mx",
         "limite_credito": Decimal("0"), "dias_credito": 0},
    ]]

    # Compras: una orden por proveedor y almacén, aprobada y recibida (genera existencias, CxP y pólizas).
    establecer_contexto(ContextoSolicitud(usuarios["compras"].id, "compras", "127.0.0.1"))
    for a in alm:
        for i, pr in enumerate(prov):
            lineas = [{"producto_id": p.id, "cantidad": Decimal(random.randint(int(p.stock_minimo) + 10,
                                                                               int(p.stock_minimo) * 3 + 20)),
                       "costo_unitario": costo} for p, costo, pi in prods if pi == i]
            oc = ordenes_compra.crear(db, {"proveedor_id": pr.id, "almacen_id": a.id, "detalles": lineas})
            ordenes_compra.aprobar(db, oc.id)
            establecer_contexto(ContextoSolicitud(usuarios["almacen"].id, "almacen", "127.0.0.1"))
            recepciones.recibir(db, oc.id, [{"detalle_oc_id": d.id, "cantidad": d.cantidad} for d in oc.detalles])
            establecer_contexto(ContextoSolicitud(usuarios["compras"].id, "compras", "127.0.0.1"))
    # Una orden pendiente de recibir para probar el Escenario 2.
    oc = ordenes_compra.crear(db, {"proveedor_id": prov[2].id, "almacen_id": alm[0].id, "detalles": [
        {"producto_id": prods[6][0].id, "cantidad": Decimal(10), "costo_unitario": prods[6][1]},
        {"producto_id": prods[8][0].id, "cantidad": Decimal(12), "costo_unitario": prods[8][1]}]})
    ordenes_compra.aprobar(db, oc.id)

    # Ventas de los últimos 30 días.
    for dias_atras in range(30, -1, -1):
        for _ in range(random.randint(1, 4)):
            vendedor = random.choice([usuarios["ventas"], usuarios["ventas2"]])
            establecer_contexto(ContextoSolicitud(vendedor.id, vendedor.usuario, "127.0.0.1"))
            a = random.choice(alm)
            cli = random.choice(clis)
            lineas = [{"producto_id": p.id, "cantidad": Decimal(random.randint(1, 4)),
                       "descuento_pct": random.choice([Decimal("0"), Decimal("0"), Decimal("0.05")])}
                      for p, _c, _pi in random.sample(prods, random.randint(1, 3))]
            try:
                ov, _ = ordenes_venta.registrar(db, {"cliente_id": cli.id, "almacen_id": a.id, "lineas": lineas})
            except Exception:
                db.rollback()
                continue
            fecha = date.today() - timedelta(days=dias_atras)
            db.execute(update(OrdenVenta).where(OrdenVenta.id == ov.id).values(fecha=fecha))
            db.execute(update(Poliza).where(Poliza.referencia_tipo == "OrdenVenta", Poliza.referencia_id == ov.id)
                       .values(fecha=fecha))
            db.execute(update(CuentaPorCobrar).where(CuentaPorCobrar.orden_venta_id == ov.id).values(
                fecha=fecha, vencimiento=fecha + timedelta(days=cli.dias_credito)))
            db.commit()
            if cli.dias_credito == 0 or random.random() < 0.4:
                cxc = db.scalar(select(CuentaPorCobrar).where(CuentaPorCobrar.orden_venta_id == ov.id))
                establecer_contexto(ContextoSolicitud(usuarios["contador"].id, "contador", "127.0.0.1"))
                pagos.registrar(db, "COBRO", cxc.id, cxc.saldo, "TRANSFERENCIA", f"Cobro {ov.folio}")

    # Ajuste de inventario por conteo (con póliza)
    establecer_contexto(ContextoSolicitud(usuarios["almacen"].id, "almacen", "127.0.0.1"))
    e = existencias.disponibilidad(db, prods[0][0].id)["por_almacen"][0]
    existencias.movimiento_manual(db, prods[0][0].id, e["almacen_id"], "AJUSTE", None, "Conteo físico mensual",
                                  Decimal(e["cantidad"]) - 2)

    # Recursos humanos
    establecer_contexto(ContextoSolicitud(usuarios["rrhh"].id, "rrhh", "127.0.0.1"))
    personal = [
        ("E-001", "Samuel Maciel", "MASA750101AB1", "Dirección", "Director general", "Ciudad de México", "95000",
         date(2014, 1, 6), "director"),
        ("E-002", "Julian", "JULI850202CD2", "Compras", "Gerente de compras", "Ciudad de México", "42000",
         date(2018, 6, 15), "compras"),
        ("E-003", "Jorge Ramírez", "RAJO900303EF3", "Almacén", "Encargado de almacén", "Ciudad de México", "22000",
         date(2019, 1, 10), "almacen"),
        ("E-004", "Diana Torres", "TODI920404GH4", "Ventas", "Ejecutiva de ventas", "Guadalajara", "25000",
         date(2021, 9, 1), "ventas"),
        ("E-005", "Óscar Herrera", "HEOS930505IJ5", "Ventas", "Ejecutivo de ventas", "Monterrey", "25000",
         date(2022, 2, 14), "ventas2"),
        ("E-006", "Patricia Lozano", "LOPA800606KL6", "Finanzas", "Contadora", "Ciudad de México", "38000",
         date(2016, 11, 7), "contador"),
        ("E-007", "Mónica Fuentes", "FUMO880707MN7", "Recursos humanos", "Coordinadora de RR. HH.",
         "Ciudad de México", "30000", date(2020, 4, 20), "rrhh"),
        ("E-008", "Arturo", "ARTU950808OP8", "Almacén", "Auxiliar de almacén", "Monterrey", "14000",
         date(2024, 8, 5), "auxiliar"),
        ("E-009", "Corona", "CORO780909QR9", "Dirección", "Gerente general", "Ciudad de México", "85000",
         date(2015, 3, 1), "gerente"),
    ]
    emps = []
    for num, nombre, rfc, depto, puesto, sede, salario, ingreso, u in personal:
        emps.append(empleados.crear(db, {"numero": num, "nombre": nombre, "rfc": rfc, "departamento": depto,
                                         "puesto": puesto, "sede": sede, "salario_mensual": Decimal(salario),
                                         "fecha_ingreso": ingreso,
                                         "usuario_id": (admin.id if u == USUARIO_PRINCIPAL else usuarios[u].id) if u else None,
                                         "correo": f"{u}@techsupply.local" if u else None}))
    for d in range(14, 0, -1):
        dia = date.today() - timedelta(days=d)
        if dia.weekday() >= 5:
            continue
        for emp in emps:
            if random.random() < 0.06:
                continue
            entrada = time(8, random.randint(40, 59)) if random.random() < 0.85 else time(9, random.randint(5, 30))
            db.add(Asistencia(empleado_id=emp.id, fecha=dia, hora_entrada=entrada,
                              hora_salida=time(18, random.randint(0, 30))))
    db.commit()
    inicio = date.today() + timedelta(days=21)
    while inicio.weekday() != 0:
        inicio += timedelta(days=1)
    vacaciones.solicitar(db, emps[3].id, inicio, inicio + timedelta(days=4), "Viaje familiar")
    print(f"Demo creada: {len(alm)} almacenes, {len(prods)} productos, {len(clis)} clientes, "
          f"{len(emps)} empleados y {len(usuarios)} usuarios (contraseña: {contrasena}).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--demo", action="store_true", help="Cargar datos de demostración")
    parser.add_argument("--reset", action="store_true", help="Borrar y volver a crear todas las tablas")
    args = parser.parse_args()
    if args.reset:
        Base.metadata.drop_all(engine)
        with engine.begin() as c:
            c.execute(text("DROP FUNCTION IF EXISTS auditoria_solo_insercion() CASCADE"))
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        generada = crear_base(db, os.getenv("ADMIN_CONTRASENA"))
        if generada:
            print(f"Usuario principal creado: {USUARIO_PRINCIPAL} / {generada}  (cámbiela al entrar)")
        if args.demo:
            crear_demo(db, os.getenv("DEMO_CONTRASENA", "TechSupply2026"))
    print("Base de datos lista.")


if __name__ == "__main__":
    main()
