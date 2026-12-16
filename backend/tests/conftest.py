"""Las pruebas usan una base PostgreSQL aparte (TEST_DATABASE_URL), que se borra y recrea."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # aporta TEST_DATABASE_URL si existe
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://techsupply:techsupply@localhost:5432/techsupply_test")
os.environ["WORKER_HABILITADO"] = "false"
# Las pruebas verifican la política de contraseñas del despliegue, aunque el .env de pruebas la relaje.
os.environ["PASSWORD_MIN_LONGITUD"] = "8"
os.environ["PASSWORD_POLITICA_ESTRICTA"] = "true"
os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="erp_test_")
os.environ.setdefault("BLOQUEO_MINUTOS", "15")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.init_db import crear_base, crear_demo  # noqa: E402
from app.main import app  # noqa: E402

CONTRASENA = "TechSupply2026"


@pytest.fixture(scope="session", autouse=True)
def base_de_datos():
    Base.metadata.drop_all(engine)
    with engine.begin() as c:
        c.execute(text("DROP FUNCTION IF EXISTS auditoria_solo_insercion() CASCADE"))
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        crear_base(db, "Admin2026x")
        crear_demo(db, CONTRASENA)
    yield


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


_tokens: dict[str, dict] = {}


def login(client: TestClient, usuario: str, contrasena: str | None = None) -> dict:
    contrasena = contrasena or ("Admin2026x" if usuario == "director" else CONTRASENA)
    r = client.post("/api/auth/login", json={"usuario": usuario, "contrasena": contrasena})
    assert r.status_code == 200, r.text
    client.cookies.clear()  # las pruebas usan la cabecera Bearer
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def h(client):
    """Cabeceras por usuario: h('ventas')."""

    def obtener(usuario: str) -> dict:
        if usuario not in _tokens:
            _tokens[usuario] = login(client, usuario)
        return _tokens[usuario]

    return obtener
