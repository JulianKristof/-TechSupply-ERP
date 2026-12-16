"""Importa todos los modelos para que SQLAlchemy conozca el esquema completo."""
from app.shared.audit import RegistroAuditoria  # noqa: F401
from app.shared.auth.models import Permiso, Rol, Sesion, Usuario  # noqa: F401
from app.shared.notifications import EnvioNotificacion, Notificacion, PlantillaMensaje  # noqa: F401
from app.shared.reporting import ArchivoReporte, ReporteProgramado  # noqa: F401
from app.modules.inventario.models import Almacen, Existencia, MovimientoInventario, Producto  # noqa: F401
from app.modules.compras.models import (  # noqa: F401
    DetalleOC, DetalleRecepcion, OrdenCompra, Proveedor, Recepcion, Requisicion)
from app.modules.ventas.models import Cliente, DetalleOV, Factura, OrdenVenta  # noqa: F401
from app.modules.contabilidad.models import (  # noqa: F401
    CuentaContable, CuentaPorCobrar, CuentaPorPagar, MovimientoPoliza, Pago, Poliza)
from app.modules.rrhh.models import Asistencia, DetalleNomina, Empleado, Nomina, SolicitudVacaciones  # noqa: F401
