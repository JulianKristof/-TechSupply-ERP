"""Componente de Notificaciones (sección 9.7).

El módulo de negocio solo indica el evento, los destinatarios y los datos:

    notificaciones.notificar(db, "stock_bajo", ["rol:Almacen", "rol:Compras"], {"sku": ...})

- Avisos en la aplicación: tabla `notificacion` que consulta el frontend.
- Email y SMS: se encolan en `envio_notificacion` dentro de la misma transacción
  (patrón «outbox») y un proceso en segundo plano los envía, con hasta 3 reintentos.
- Respeta las preferencias de cada usuario (recibir_email / recibir_sms).
"""
from __future__ import annotations

import logging
import smtplib
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Iterable

import httpx
from sqlalchemy import DateTime, ForeignKey, String, Text, func, or_, select, update
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.config import settings
from app.database import Base
from app.shared.auth.models import Rol, Usuario

log = logging.getLogger("erp.notificaciones")

CANAL_APP, CANAL_EMAIL, CANAL_SMS = "app", "email", "sms"


class PlantillaMensaje(Base):
    __tablename__ = "plantilla_mensaje"

    id: Mapped[int] = mapped_column(primary_key=True)
    evento: Mapped[str] = mapped_column(String(60), unique=True)
    asunto: Mapped[str] = mapped_column(String(200))
    cuerpo: Mapped[str] = mapped_column(Text)
    canales: Mapped[str] = mapped_column(String(40), default="app,email")


class Notificacion(Base):
    __tablename__ = "notificacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), index=True)
    evento: Mapped[str] = mapped_column(String(60))
    titulo: Mapped[str] = mapped_column(String(200))
    mensaje: Mapped[str] = mapped_column(Text)
    enlace: Mapped[str | None] = mapped_column(String(200))
    leida: Mapped[bool] = mapped_column(default=False, index=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EnvioNotificacion(Base):
    """Cola de envíos externos (email/SMS)."""

    __tablename__ = "envio_notificacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    evento: Mapped[str] = mapped_column(String(60))
    canal: Mapped[str] = mapped_column(String(10))
    destino: Mapped[str] = mapped_column(String(120))
    asunto: Mapped[str] = mapped_column(String(200))
    cuerpo: Mapped[str] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(12), default="PENDIENTE", index=True)  # PENDIENTE/ENVIADO/FALLIDO
    intentos: Mapped[int] = mapped_column(default=0)
    ultimo_error: Mapped[str | None] = mapped_column(Text)
    proximo_intento: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    enviado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# --------------------------------------------------------------------- canales
class Canal(ABC):
    @abstractmethod
    def enviar(self, destino: str, asunto: str, cuerpo: str) -> None: ...


def _registro_simulado(nombre: str, destino: str, asunto: str, cuerpo: str) -> None:
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    with open(settings.storage_dir / f"{nombre}_simulados.log", "a", encoding="utf-8") as fh:
        fh.write(f"[{datetime.now().isoformat(timespec='seconds')}] para={destino} | {asunto}\n{cuerpo}\n---\n")


class CanalEmail(Canal):
    def enviar(self, destino, asunto, cuerpo):
        if not settings.smtp_host:  # modo desarrollo: se registra en archivo
            _registro_simulado("correos", destino, asunto, cuerpo)
            return
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = settings.smtp_remitente, destino, asunto
        msg.set_content(cuerpo)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_puerto, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_usuario:
                smtp.login(settings.smtp_usuario, settings.smtp_contrasena)
            smtp.send_message(msg)


class CanalSms(Canal):
    def enviar(self, destino, asunto, cuerpo):
        if not settings.sms_api_url:
            _registro_simulado("sms", destino, asunto, cuerpo)
            return
        r = httpx.post(settings.sms_api_url, timeout=10,
                       headers={"Authorization": f"Bearer {settings.sms_api_token}"},
                       json={"to": destino, "message": f"{asunto}: {cuerpo}"[:300]})
        r.raise_for_status()


class _Formato(dict):
    def __missing__(self, clave):
        return "{" + clave + "}"


class INotificationService(ABC):
    @abstractmethod
    def notificar(self, db: Session, evento: str, destinatarios: Iterable[Any], datos: dict | None = None,
                  canales: Iterable[str] | None = None) -> int: ...

    @abstractmethod
    def listar_no_leidas(self, db: Session, usuario_id: int) -> list[Notificacion]: ...

    @abstractmethod
    def marcar_leida(self, db: Session, id_notificacion: int, usuario_id: int) -> None: ...


class NotificationService(INotificationService):
    def __init__(self):
        self.canales: dict[str, Canal] = {CANAL_EMAIL: CanalEmail(), CANAL_SMS: CanalSms()}

    # ----------------------------------------------------------------- envío
    def resolver_destinatarios(self, db: Session, destinatarios: Iterable[Any]) -> list[Usuario]:
        ids: set[int] = set()
        roles: set[str] = set()
        for d in destinatarios:
            if isinstance(d, int):
                ids.add(d)
            elif isinstance(d, Usuario):
                ids.add(d.id)
            elif isinstance(d, str) and d.startswith("rol:"):
                roles.add(d[4:])
            elif isinstance(d, str) and d.startswith("usuario:") and d[8:].isdigit():
                ids.add(int(d[8:]))
            else:
                log.warning("Destinatario de notificación no válido; se omite: %r", d)
        if not ids and not roles:
            return []
        consulta = select(Usuario).join(Rol).where(Usuario.activo.is_(True))
        condiciones = []
        if ids:
            condiciones.append(Usuario.id.in_(ids))
        if roles:
            condiciones.append(Rol.nombre.in_(roles))
        return list(db.scalars(consulta.where(or_(*condiciones))).unique())

    def _plantilla(self, db: Session, evento: str) -> PlantillaMensaje:
        p = db.scalar(select(PlantillaMensaje).where(PlantillaMensaje.evento == evento))
        return p or PlantillaMensaje(evento=evento, asunto=evento.replace("_", " ").capitalize(),
                                     cuerpo="{mensaje}", canales="app")

    def notificar(self, db, evento, destinatarios, datos=None, canales=None):
        datos = dict(datos or {})
        plantilla = self._plantilla(db, evento)
        canales = set(canales or plantilla.canales.split(","))
        asunto = plantilla.asunto.format_map(_Formato(datos))
        cuerpo = plantilla.cuerpo.format_map(_Formato(datos))
        usuarios = self.resolver_destinatarios(db, destinatarios)
        for u in usuarios:
            if CANAL_APP in canales:
                db.add(Notificacion(usuario_id=u.id, evento=evento, titulo=asunto, mensaje=cuerpo,
                                    enlace=datos.get("enlace")))
            if CANAL_EMAIL in canales and u.recibir_email and u.correo:
                db.add(EnvioNotificacion(usuario_id=u.id, evento=evento, canal=CANAL_EMAIL, destino=u.correo,
                                         asunto=asunto, cuerpo=cuerpo))
            if CANAL_SMS in canales and u.recibir_sms and u.telefono:
                db.add(EnvioNotificacion(usuario_id=u.id, evento=evento, canal=CANAL_SMS, destino=u.telefono,
                                         asunto=asunto, cuerpo=cuerpo))
        return len(usuarios)

    # ----------------------------------------------------------------- consulta
    def listar_no_leidas(self, db, usuario_id):
        return list(db.scalars(select(Notificacion).where(
            Notificacion.usuario_id == usuario_id, Notificacion.leida.is_(False)
        ).order_by(Notificacion.creada_en.desc()).limit(100)))

    def listar(self, db: Session, usuario_id: int, limite: int = 50) -> list[Notificacion]:
        return list(db.scalars(select(Notificacion).where(Notificacion.usuario_id == usuario_id)
                               .order_by(Notificacion.creada_en.desc()).limit(limite)))

    def marcar_leida(self, db, id_notificacion, usuario_id):
        db.execute(update(Notificacion).where(Notificacion.id == id_notificacion,
                                              Notificacion.usuario_id == usuario_id).values(leida=True))

    def marcar_todas_leidas(self, db: Session, usuario_id: int) -> None:
        db.execute(update(Notificacion).where(Notificacion.usuario_id == usuario_id).values(leida=True))

    # ----------------------------------------------------------------- cola
    def procesar_pendientes(self, db: Session, limite: int = 50) -> int:
        """Envía los mensajes pendientes. SKIP LOCKED permite varias instancias en paralelo."""
        ahora = datetime.now(timezone.utc)
        pendientes = list(db.scalars(
            select(EnvioNotificacion)
            .where(EnvioNotificacion.estado == "PENDIENTE", EnvioNotificacion.proximo_intento <= ahora)
            .order_by(EnvioNotificacion.id).limit(limite).with_for_update(skip_locked=True)
        ))
        for envio in pendientes:
            envio.intentos += 1
            try:
                self.canales[envio.canal].enviar(envio.destino, envio.asunto, envio.cuerpo)
                envio.estado, envio.enviado_en, envio.ultimo_error = "ENVIADO", ahora, None
            except Exception as exc:  # se registra el resultado de cada envío
                envio.ultimo_error = f"{type(exc).__name__}: {exc}"[:1000]
                if envio.intentos >= settings.notificaciones_max_intentos:
                    envio.estado = "FALLIDO"
                else:
                    envio.proximo_intento = ahora + timedelta(seconds=30 * 2 ** (envio.intentos - 1))
                log.warning("Fallo al enviar %s #%s (intento %s): %s", envio.canal, envio.id, envio.intentos, exc)
        db.commit()
        return len(pendientes)


notificaciones = NotificationService()
