import Catalogo from '../componentes/Catalogo'
import { Estado, useOpciones } from '../componentes/ui'
import { dinero, fecha, fechaHora, numero } from '../lib/api'

const activo = { clave: 'activo', titulo: 'Estado', render: (f) => (f.activo ? 'Activo' : 'Baja') }

export function Productos() {
  const proveedores = useOpciones('/proveedores', 'razon_social')
  return (
    <Catalogo
      titulo="Productos" descripcion="Catálogo con SKU único (RF-01)." ruta="/productos" permiso="inventario" orden="sku"
      columnas={[
        { clave: 'sku', titulo: 'SKU', orden: 'sku', render: (f) => <code>{f.sku}</code> },
        { clave: 'nombre', titulo: 'Nombre', orden: 'nombre' },
        { clave: 'categoria', titulo: 'Categoría', orden: 'categoria' },
        { clave: 'precio_venta', titulo: 'Precio', orden: 'precio_venta', alinear: 'der', render: (f) => dinero(f.precio_venta) },
        { clave: 'costo_promedio', titulo: 'Costo prom.', alinear: 'der', render: (f) => dinero(f.costo_promedio) },
        { clave: 'stock_minimo', titulo: 'Mínimo', alinear: 'der', render: (f) => numero(f.stock_minimo) },
      ]}
      valoresIniciales={{ unidad: 'PZA', stock_minimo: '0' }}
      campos={[
        { nombre: 'sku', etiqueta: 'SKU', requerido: true, ayuda: 'Mayúsculas, números y guiones' },
        { nombre: 'nombre', etiqueta: 'Nombre', requerido: true },
        { nombre: 'categoria', etiqueta: 'Categoría', requerido: true },
        { nombre: 'unidad', etiqueta: 'Unidad' },
        { nombre: 'precio_venta', etiqueta: 'Precio de venta', tipo: 'number', requerido: true },
        { nombre: 'stock_minimo', etiqueta: 'Stock mínimo', tipo: 'number' },
        { nombre: 'proveedor_id', etiqueta: 'Proveedor habitual', tipo: 'select', opciones: proveedores, entero: true },
        { nombre: 'descripcion', etiqueta: 'Descripción', tipo: 'textarea', ancho: true },
      ]}
    />
  )
}

export function Almacenes() {
  return (
    <Catalogo
      titulo="Almacenes" ruta="/almacenes" permiso="inventario" orden="codigo"
      columnas={[
        { clave: 'codigo', titulo: 'Código', orden: 'codigo' }, { clave: 'nombre', titulo: 'Nombre' },
        { clave: 'sede', titulo: 'Sede', orden: 'sede' }, { clave: 'direccion', titulo: 'Dirección' },
      ]}
      campos={[
        { nombre: 'codigo', etiqueta: 'Código', requerido: true }, { nombre: 'nombre', etiqueta: 'Nombre', requerido: true },
        { nombre: 'sede', etiqueta: 'Sede', requerido: true }, { nombre: 'direccion', etiqueta: 'Dirección', ancho: true },
      ]}
    />
  )
}

export function Proveedores() {
  return (
    <Catalogo
      titulo="Proveedores" descripcion="Registro y consulta de proveedores (RF-02)." ruta="/proveedores" permiso="compras" orden="razon_social"
      columnas={[
        { clave: 'rfc', titulo: 'RFC', orden: 'rfc', render: (f) => <code>{f.rfc}</code> },
        { clave: 'razon_social', titulo: 'Razón social', orden: 'razon_social' },
        { clave: 'contacto', titulo: 'Contacto' }, { clave: 'correo', titulo: 'Correo' },
        { clave: 'dias_credito', titulo: 'Crédito (días)', alinear: 'der', orden: 'dias_credito' },
      ]}
      valoresIniciales={{ dias_credito: '30' }}
      campos={[
        { nombre: 'rfc', etiqueta: 'RFC', requerido: true }, { nombre: 'razon_social', etiqueta: 'Razón social', requerido: true },
        { nombre: 'contacto', etiqueta: 'Contacto' }, { nombre: 'correo', etiqueta: 'Correo', tipo: 'email' },
        { nombre: 'telefono', etiqueta: 'Teléfono' }, { nombre: 'dias_credito', etiqueta: 'Días de crédito', tipo: 'number', entero: true },
        { nombre: 'direccion', etiqueta: 'Dirección', ancho: true },
      ]}
    />
  )
}

export function Clientes() {
  return (
    <Catalogo
      titulo="Clientes" descripcion="Registro y consulta de clientes (RF-03)." ruta="/clientes" permiso="ventas" orden="nombre"
      columnas={[
        { clave: 'rfc', titulo: 'RFC', render: (f) => <code>{f.rfc}</code> },
        { clave: 'nombre', titulo: 'Nombre', orden: 'nombre' }, { clave: 'correo', titulo: 'Correo' },
        { clave: 'limite_credito', titulo: 'Límite de crédito', alinear: 'der', orden: 'limite_credito', render: (f) => dinero(f.limite_credito) },
        { clave: 'dias_credito', titulo: 'Días', alinear: 'der', render: (f) => (f.dias_credito ? f.dias_credito : 'Contado') },
      ]}
      valoresIniciales={{ limite_credito: '0', dias_credito: '0' }}
      campos={[
        { nombre: 'rfc', etiqueta: 'RFC', requerido: true, ayuda: 'Público en general: XAXX010101000' },
        { nombre: 'nombre', etiqueta: 'Nombre o razón social', requerido: true },
        { nombre: 'correo', etiqueta: 'Correo', tipo: 'email' }, { nombre: 'telefono', etiqueta: 'Teléfono' },
        { nombre: 'limite_credito', etiqueta: 'Límite de crédito', tipo: 'number' },
        { nombre: 'dias_credito', etiqueta: 'Días de crédito (0 = contado)', tipo: 'number', entero: true },
        { nombre: 'direccion', etiqueta: 'Dirección', ancho: true },
      ]}
    />
  )
}

export function Empleados() {
  const usuarios = useOpciones('/usuarios', (u) => `${u.usuario} — ${u.nombre}`)
  return (
    <Catalogo
      titulo="Empleados" descripcion="Datos básicos del personal (RF-14)." ruta="/empleados" permiso="rrhh" orden="numero"
      columnas={[
        { clave: 'numero', titulo: 'Núm.', orden: 'numero' }, { clave: 'nombre', titulo: 'Nombre', orden: 'nombre' },
        { clave: 'departamento', titulo: 'Departamento', orden: 'departamento' }, { clave: 'puesto', titulo: 'Puesto' },
        { clave: 'sede', titulo: 'Sede' }, { clave: 'fecha_ingreso', titulo: 'Ingreso', orden: 'fecha_ingreso', render: (f) => fecha(f.fecha_ingreso) },
      ]}
      campos={[
        { nombre: 'numero', etiqueta: 'Número', requerido: true }, { nombre: 'nombre', etiqueta: 'Nombre', requerido: true },
        { nombre: 'rfc', etiqueta: 'RFC', requerido: true }, { nombre: 'correo', etiqueta: 'Correo', tipo: 'email' },
        { nombre: 'telefono', etiqueta: 'Teléfono' }, { nombre: 'departamento', etiqueta: 'Departamento', requerido: true },
        { nombre: 'puesto', etiqueta: 'Puesto', requerido: true }, { nombre: 'sede', etiqueta: 'Sede' },
        { nombre: 'salario_mensual', etiqueta: 'Salario mensual', tipo: 'number', requerido: true },
        { nombre: 'fecha_ingreso', etiqueta: 'Fecha de ingreso', tipo: 'date', requerido: true },
        { nombre: 'usuario_id', etiqueta: 'Usuario del sistema', tipo: 'select', opciones: usuarios, entero: true },
      ]}
    />
  )
}

export function CuentasContables() {
  const tipos = ['ACTIVO', 'PASIVO', 'CAPITAL', 'INGRESO', 'COSTO', 'GASTO'].map((t) => ({ valor: t, texto: t }))
  return (
    <Catalogo
      titulo="Catálogo de cuentas" ruta="/cuentas-contables" permiso="contabilidad" orden="codigo"
      columnas={[
        { clave: 'codigo', titulo: 'Cuenta', orden: 'codigo' }, { clave: 'nombre', titulo: 'Nombre' },
        { clave: 'tipo', titulo: 'Tipo' }, { clave: 'naturaleza', titulo: 'Naturaleza' },
      ]}
      campos={[
        { nombre: 'codigo', etiqueta: 'Código', requerido: true }, { nombre: 'nombre', etiqueta: 'Nombre', requerido: true },
        { nombre: 'tipo', etiqueta: 'Tipo', tipo: 'select', opciones: tipos, requerido: true },
        { nombre: 'naturaleza', etiqueta: 'Naturaleza', tipo: 'select', requerido: true,
          opciones: [{ valor: 'DEUDORA', texto: 'Deudora' }, { valor: 'ACREEDORA', texto: 'Acreedora' }] },
      ]}
    />
  )
}

export function Usuarios() {
  const roles = useOpciones('/roles', 'nombre')
  const nombreRol = (id) => roles.find((r) => r.valor === id)?.texto || id
  return (
    <Catalogo
      titulo="Usuarios y permisos" descripcion="Gestión de usuarios y roles (RF-13)." ruta="/usuarios" permiso="usuarios" orden="usuario"
      columnas={[
        { clave: 'usuario', titulo: 'Usuario', orden: 'usuario' }, { clave: 'nombre', titulo: 'Nombre', orden: 'nombre' },
        { clave: 'rol_id', titulo: 'Rol', render: (f) => nombreRol(f.rol_id) },
        { clave: 'ultimo_acceso', titulo: 'Último acceso', render: (f) => fechaHora(f.ultimo_acceso) },
        { clave: 'bloqueado_hasta', titulo: 'Estado', render: (f) =>
          f.bloqueado_hasta && new Date(f.bloqueado_hasta) > new Date() ? <Estado valor="RECHAZADA" /> : activo.render(f) },
      ]}
      valoresIniciales={{ recibir_email: true, activo: true }}
      campos={[
        { nombre: 'usuario', etiqueta: 'Usuario', requerido: true }, { nombre: 'nombre', etiqueta: 'Nombre', requerido: true },
        { nombre: 'correo', etiqueta: 'Correo', tipo: 'email', requerido: true }, { nombre: 'telefono', etiqueta: 'Teléfono (SMS)' },
        { nombre: 'rol_id', etiqueta: 'Rol', tipo: 'select', opciones: roles, entero: true, requerido: true },
        { nombre: 'contrasena', etiqueta: 'Contraseña', tipo: 'password', ayuda: 'Obligatoria al crear; deje vacío para conservarla' },
        { nombre: 'recibir_email', etiqueta: 'Recibir avisos por correo', tipo: 'checkbox' },
        { nombre: 'recibir_sms', etiqueta: 'Recibir avisos por SMS', tipo: 'checkbox' },
        { nombre: 'activo', etiqueta: 'Activo', tipo: 'checkbox' },
        { nombre: 'desbloquear', etiqueta: 'Desbloquear cuenta', tipo: 'checkbox' },
      ]}
    />
  )
}
