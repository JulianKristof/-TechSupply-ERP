"""Componente de Autenticación (9.3)."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from app.database import SessionLocal
from app.shared.auth import permiso_coincide
from app.shared.auth.models import Sesion, Usuario
from app.shared.notifications import Notificacion
from tests.conftest import CONTRASENA, login


def test_login_correcto_devuelve_perfil_y_permisos(client):
    r = client.post("/api/auth/login", json={"usuario": "ventas", "contrasena": CONTRASENA})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["usuario"]["rol"] == "Ventas"
    assert "ventas.crear" in cuerpo["usuario"]["permisos"]
    assert "erp_token" in r.cookies and "erp_csrf" in r.cookies
    client.cookies.clear()


def test_credenciales_incorrectas_mensaje_generico(client):
    r1 = client.post("/api/auth/login", json={"usuario": "ventas", "contrasena": "malaclave1"})
    r2 = client.post("/api/auth/login", json={"usuario": "noexiste", "contrasena": "malaclave1"})
    assert r1.status_code == r2.status_code == 401
    assert r1.json()["detalle"] == r2.json()["detalle"]


def test_bloqueo_tras_intentos_fallidos_y_aviso(client, h):
    for _ in range(4):
        assert client.post("/api/auth/login", json={"usuario": "ventas2", "contrasena": "x1x1x1x1"}).status_code == 401
    r = client.post("/api/auth/login", json={"usuario": "ventas2", "contrasena": "x1x1x1x1"})
    assert r.status_code == 423
    # Ni con la contraseña correcta entra mientras dure el bloqueo
    assert client.post("/api/auth/login", json={"usuario": "ventas2", "contrasena": CONTRASENA}).status_code == 423
    with SessionLocal() as db:
        avisos = db.scalars(select(Notificacion).where(Notificacion.evento == "cuenta_bloqueada")).all()
        assert avisos, "se debe notificar el bloqueo"
    # El administrador la desbloquea
    u = client.get("/api/usuarios?q=ventas2", headers=h("director")).json()["elementos"][0]
    datos = {k: u[k] for k in ("usuario", "nombre", "correo", "telefono", "rol_id", "recibir_email", "recibir_sms",
                               "activo")}
    r = client.put(f"/api/usuarios/{u['id']}", json={**datos, "desbloquear": True, "version": u["version"]},
                   headers=h("director"))
    assert r.status_code == 200, r.text
    assert client.post("/api/auth/login", json={"usuario": "ventas2", "contrasena": CONTRASENA}).status_code == 200
    client.cookies.clear()


def test_permiso_por_rol(client, h):
    nuevo = {"rfc": "AAA010101AA1", "razon_social": "Proveedor de prueba"}
    assert client.post("/api/proveedores", json=nuevo, headers=h("ventas")).status_code == 403
    assert client.get("/api/auditoria", headers=h("ventas")).status_code == 403
    assert client.get("/api/auditoria", headers=h("contador")).status_code == 200
    assert client.get("/api/productos").status_code == 401


def test_comodines_de_permiso():
    assert permiso_coincide("*", "ventas.crear")
    assert permiso_coincide("ventas.*", "ventas.crear")
    assert permiso_coincide("*.consultar", "compras.consultar")
    assert not permiso_coincide("*.consultar", "compras.crear")
    assert not permiso_coincide("ventas.*", "compras.crear")


def test_csrf_con_cookie(client):
    r = client.post("/api/auth/login", json={"usuario": "almacen", "contrasena": CONTRASENA})
    csrf = r.json()["csrf"]
    req = {"producto_id": 1, "cantidad": 1, "justificacion": "Prueba CSRF"}
    sin = client.post("/api/requisiciones", json=req)
    assert sin.status_code == 403 and "CSRF" in sin.json()["detalle"]
    con = client.post("/api/requisiciones", json=req, headers={"X-CSRF-Token": csrf})
    assert con.status_code == 201, con.text
    assert client.get("/api/auth/yo").status_code == 200  # GET no requiere CSRF
    client.cookies.clear()


def test_sesion_inactiva_se_cierra(client):
    cab = login(client, "rrhh")
    with SessionLocal() as db:
        u = db.scalar(select(Usuario).where(Usuario.usuario == "rrhh"))
        db.execute(update(Sesion).where(Sesion.usuario_id == u.id, Sesion.cerrada_en.is_(None))
                   .values(ultimo_uso=datetime.now(timezone.utc) - timedelta(minutes=31)))
        db.commit()
    r = client.get("/api/auth/yo", headers=cab)
    assert r.status_code == 401 and "inactividad" in r.json()["detalle"]


def test_logout_invalida_token_y_refrescar(client):
    cab = login(client, "gerente")
    r = client.post("/api/auth/refrescar", headers=cab)
    assert r.status_code == 200
    client.cookies.clear()
    cab2 = {"Authorization": f"Bearer {r.json()['token']}"}
    assert client.post("/api/auth/logout", headers=cab2).status_code == 204
    assert client.get("/api/auth/yo", headers=cab2).status_code == 401
    assert client.get("/api/auth/yo", headers=cab).status_code == 401  # misma sesión


def test_politica_de_contrasena(client):
    cab = login(client, "compras")
    r = client.post("/api/auth/cambiar-contrasena", json={"actual": CONTRASENA, "nueva": "corta"}, headers=cab)
    assert r.status_code == 400
    codigos = {e["codigo"] for e in r.json()["errores"]}
    assert {"CONTRASENA_CORTA", "CONTRASENA_DEBIL"} <= codigos
    r = client.post("/api/auth/cambiar-contrasena", json={"actual": "otra1234", "nueva": "NuevaClave99"}, headers=cab)
    assert r.json()["errores"][0]["codigo"] == "CONTRASENA_INCORRECTA"
