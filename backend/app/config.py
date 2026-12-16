"""Configuración central (paquete config de la vista de implementación).

Todos los valores ajustables se leen de variables de entorno o del archivo .env,
de modo que el comportamiento cambia sin modificar el código (criterio 9.1).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _bool(nombre: str, defecto: bool) -> bool:
    valor = os.getenv(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}


def _lista(nombre: str, defecto: str) -> list[str]:
    return [v.strip() for v in os.getenv(nombre, defecto).split(",") if v.strip()]


@dataclass(frozen=True)
class Settings:
    # Base de datos
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://techsupply:techsupply@localhost:5432/techsupply_erp"
    )

    # Autenticación (9.3)
    secret_key: str = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion")
    token_minutos: int = int(os.getenv("TOKEN_MINUTOS", "30"))
    sesion_inactividad_minutos: int = int(os.getenv("SESION_INACTIVIDAD_MINUTOS", "30"))
    login_max_intentos: int = int(os.getenv("LOGIN_MAX_INTENTOS", "5"))
    bloqueo_minutos: int = int(os.getenv("BLOQUEO_MINUTOS", "15"))
    password_min_longitud: int = int(os.getenv("PASSWORD_MIN_LONGITUD", "8"))
    # true: exige combinar letras y números. Desactivar solo durante las pruebas del prototipo.
    password_politica_estricta: bool = _bool("PASSWORD_POLITICA_ESTRICTA", True)
    cookie_segura: bool = _bool("COOKIE_SEGURA", False)

    # Búsqueda (9.4)
    pagina_defecto: int = int(os.getenv("PAGINA_DEFECTO", "20"))
    pagina_maxima: int = int(os.getenv("PAGINA_MAXIMA", "100"))

    # Reglas de negocio configurables (9.8)
    iva_tasa: Decimal = Decimal(os.getenv("IVA_TASA", "0.16"))
    descuento_maximo: Decimal = Decimal(os.getenv("DESCUENTO_MAXIMO", "0.15"))

    # Reportería (9.5)
    reporte_umbral_segundos: float = float(os.getenv("REPORTE_UMBRAL_SEGUNDOS", "5"))
    storage_dir: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))

    # Notificaciones (9.7)
    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_puerto: int = int(os.getenv("SMTP_PUERTO", "587"))
    smtp_usuario: str = os.getenv("SMTP_USUARIO", "")
    smtp_contrasena: str = os.getenv("SMTP_CONTRASENA", "")
    smtp_remitente: str = os.getenv("SMTP_REMITENTE", "erp@techsupply.local")
    sms_api_url: str = os.getenv("SMS_API_URL", "")
    sms_api_token: str = os.getenv("SMS_API_TOKEN", "")
    notificaciones_max_intentos: int = int(os.getenv("NOTIFICACIONES_MAX_INTENTOS", "3"))
    dias_aviso_vencimiento: int = int(os.getenv("DIAS_AVISO_VENCIMIENTO", "3"))

    # Procesamiento asíncrono (cola)
    worker_habilitado: bool = _bool("WORKER_HABILITADO", True)
    worker_intervalo_segundos: float = float(os.getenv("WORKER_INTERVALO_SEGUNDOS", "5"))

    # Web
    cors_origenes: list[str] = field(default_factory=lambda: _lista("CORS_ORIGENES", "http://localhost:5173"))
    docs_habilitados: bool = _bool("DOCS_HABILITADOS", True)


settings = Settings()
