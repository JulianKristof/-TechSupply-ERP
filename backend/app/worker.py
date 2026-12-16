"""Procesamiento asíncrono (cola) — sección 7.2.

Tareas en segundo plano para que el usuario no espere:
- Envío de correos y SMS pendientes (con reintentos).
- Reportes programados.
- Aviso de pagos próximos a vencer y cierre de sesiones inactivas (cada hora).

Se ejecuta como hilo dentro de la API (WORKER_HABILITADO=true) o como proceso aparte:
    python -m app.worker
Varias instancias pueden convivir: las tareas toman filas con FOR UPDATE SKIP LOCKED.
"""
from __future__ import annotations

import logging
import threading
import time

from app.config import settings
from app.database import SessionLocal

log = logging.getLogger("erp.worker")


def ciclo(ultimo_horario: list[float]) -> None:
    from app.modules.contabilidad.service import cuentas
    from app.shared.auth import auth_service
    from app.shared.notifications import notificaciones
    from app.shared.reporting import reportes

    with SessionLocal() as db:
        notificaciones.procesar_pendientes(db)
    with SessionLocal() as db:
        reportes.ejecutar_programados(db)
    if time.monotonic() - ultimo_horario[0] >= 3600:
        with SessionLocal() as db:
            cuentas.avisar_vencimientos(db)
        with SessionLocal() as db:
            auth_service.cerrar_sesiones_inactivas(db)
        ultimo_horario[0] = time.monotonic()


def ejecutar(detener: threading.Event) -> None:
    ultimo = [float("-inf")]
    while not detener.is_set():
        try:
            ciclo(ultimo)
        except Exception:  # el proceso no debe morir por un error puntual
            log.exception("Error en el ciclo del worker")
        detener.wait(settings.worker_intervalo_segundos)


def iniciar_en_hilo() -> threading.Event:
    detener = threading.Event()
    threading.Thread(target=ejecutar, args=(detener,), name="erp-worker", daemon=True).start()
    return detener


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    import app.models  # noqa: F401
    from app.modules.reportes.definiciones import registrar_definiciones

    registrar_definiciones()
    log.info("Worker iniciado (intervalo %ss)", settings.worker_intervalo_segundos)
    try:
        ejecutar(threading.Event())
    except KeyboardInterrupt:
        pass
