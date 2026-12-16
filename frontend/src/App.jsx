import { useCallback, useEffect, useState } from 'react'
import { BrowserRouter, NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Boton, CampoClave, ErrorCaja, ProveedorAvisos } from './componentes/ui'
import { api } from './lib/api'
import { ProveedorSesion, useSesion } from './lib/sesion'
import { Almacenes, Clientes, CuentasContables, Empleados, Productos, Proveedores, Usuarios } from './paginas/Catalogos'
import { DetalleOrdenCompra, NuevaOrdenCompra, OrdenesCompra, Requisiciones } from './paginas/Compras'
import { CuentasPorCobrar, CuentasPorPagar, Polizas } from './paginas/Contabilidad'
import Inicio from './paginas/Inicio'
import { Existencias, Movimientos } from './paginas/Inventario'
import { Asistencia, Nominas, Vacaciones } from './paginas/RecursosHumanos'
import Reportes from './paginas/Reportes'
import { Auditoria, Notificaciones } from './paginas/Sistema'
import { DetallePedido, Facturas, NuevoPedido, Pedidos } from './paginas/Ventas'

// [sección, [ruta, texto, permiso requerido]]
const MENU = [
  ['Ventas', [['/ventas/pedidos', 'Pedidos', 'ventas.consultar'], ['/ventas/clientes', 'Clientes', 'ventas.consultar'],
              ['/ventas/facturas', 'Facturas', 'ventas.consultar']]],
  ['Compras', [['/compras/ordenes', 'Órdenes de compra', 'compras.consultar'], ['/compras/requisiciones', 'Requisiciones', 'compras.requisitar'],
               ['/compras/proveedores', 'Proveedores', 'compras.consultar']]],
  ['Inventario', [['/inventario/existencias', 'Existencias', 'inventario.consultar'], ['/inventario/movimientos', 'Movimientos', 'inventario.consultar'],
                  ['/inventario/productos', 'Productos', 'inventario.consultar'], ['/inventario/almacenes', 'Almacenes', 'inventario.consultar']]],
  ['Contabilidad', [['/contabilidad/polizas', 'Pólizas', 'contabilidad.consultar'], ['/contabilidad/cxc', 'Cuentas por cobrar', 'contabilidad.consultar'],
                    ['/contabilidad/cxp', 'Cuentas por pagar', 'contabilidad.consultar'], ['/contabilidad/cuentas', 'Catálogo de cuentas', 'contabilidad.consultar']]],
  ['Recursos humanos', [['/rrhh/empleados', 'Empleados', 'rrhh.consultar'], ['/rrhh/asistencia', 'Asistencia', null],
                        ['/rrhh/vacaciones', 'Vacaciones', null], ['/rrhh/nomina', 'Nómina', 'rrhh.consultar']]],
  ['Gestión', [['/reportes', 'Reportes', 'reportes.consultar'], ['/auditoria', 'Auditoría', 'auditoria.consultar'],
               ['/usuarios', 'Usuarios', 'usuarios.consultar']]],
]

function Login() {
  const { entrar } = useSesion()
  const [u, setU] = useState('')
  const [c, setC] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const enviar = async (e) => {
    e.preventDefault(); setEnviando(true); setError(null)
    try { await entrar(u, c) } catch (err) { setError(err) } finally { setEnviando(false) }
  }
  return (
    <main className="login">
      <form onSubmit={enviar} className="tarjeta login-caja">
        <div className="marca"><img src="/icono.svg" alt="" width="36" height="36" /><div><strong>TechSupply</strong><span>Sistema ERP</span></div></div>
        <div className="campo"><label htmlFor="u">Usuario</label><input id="u" autoComplete="username" value={u} onChange={(e) => setU(e.target.value)} autoFocus /></div>
        <div className="campo"><label htmlFor="c">Contraseña</label><CampoClave id="c" value={c} onChange={(e) => setC(e.target.value)} /></div>
        <ErrorCaja error={error} />
        <button className="btn btn-primario ancho" disabled={enviando || !u || !c}>{enviando ? 'Entrando…' : 'Iniciar sesión'}</button>
      </form>
    </main>
  )
}

function CambiarContrasena({ onCerrar }) {
  const [v, setV] = useState({ actual: '', nueva: '' })
  const [error, setError] = useState(null)
  const [ok, setOk] = useState(false)
  const enviar = async (e) => {
    e.preventDefault()
    try { await api('/auth/cambiar-contrasena', { metodo: 'POST', cuerpo: v }); setOk(true) } catch (err) { setError(err) }
  }
  return (
    <form className="menu-usuario tarjeta" onSubmit={enviar}>
      {ok ? <p>Contraseña actualizada.</p> : <>
        <div className="campo"><label htmlFor="ca">Contraseña actual</label><CampoClave id="ca" value={v.actual} onChange={(e) => setV({ ...v, actual: e.target.value })} /></div>
        <div className="campo"><label htmlFor="cn">Nueva contraseña</label><CampoClave id="cn" autoComplete="new-password" value={v.nueva} onChange={(e) => setV({ ...v, nueva: e.target.value })} /></div>
        <ErrorCaja error={error} />
        <button className="btn btn-primario">Cambiar</button>
      </>}
      <Boton variante="texto" onClick={onCerrar}>Cerrar</Boton>
    </form>
  )
}

function Protegida({ permiso, children }) {
  const { puede } = useSesion()
  if (permiso && !puede(permiso)) return <div className="tarjeta"><h1>Sin permiso</h1><p className="tenue">Su rol no tiene acceso a esta sección ({permiso}).</p></div>
  return children
}

function Armazon() {
  const { usuario, salir, puede } = useSesion()
  const [noLeidas, setNoLeidas] = useState(0)
  const [menuAbierto, setMenuAbierto] = useState(false)
  const [cambiando, setCambiando] = useState(false)
  const ubicacion = useLocation()
  const contar = useCallback(() => api('/notificaciones/contador').then((r) => setNoLeidas(r.no_leidas)).catch(() => {}), [])
  useEffect(() => { contar(); const t = setInterval(contar, 30000); return () => clearInterval(t) }, [contar])
  useEffect(() => { setMenuAbierto(false); contar() }, [ubicacion.pathname, contar])

  return (
    <div className="app">
      <aside className={`lateral ${menuAbierto ? 'abierto' : ''}`}>
        <NavLink to="/" className="marca"><img src="/icono.svg" alt="" width="28" height="28" /><div><strong>TechSupply</strong><span>ERP</span></div></NavLink>
        <nav aria-label="Principal">
          <NavLink to="/" end className="nav-item">Inicio</NavLink>
          {MENU.map(([seccion, items]) => {
            const visibles = items.filter(([, , p]) => !p || puede(p))
            if (!visibles.length) return null
            return (
              <div key={seccion} className="nav-seccion">
                <span>{seccion}</span>
                {visibles.map(([ruta, texto]) => <NavLink key={ruta} to={ruta} className="nav-item">{texto}</NavLink>)}
              </div>
            )
          })}
        </nav>
      </aside>
      <div className="principal">
        <header className="superior">
          <button type="button" className="btn btn-icono solo-movil" aria-label="Menú" onClick={() => setMenuAbierto(!menuAbierto)}>☰</button>
          <span className="espacio" />
          <NavLink to="/notificaciones" className="campana" aria-label={`Notificaciones: ${noLeidas} sin leer`}>
            🔔{noLeidas > 0 && <span className="contador">{noLeidas > 99 ? '99+' : noLeidas}</span>}
          </NavLink>
          <div className="usuario">
            <button type="button" className="btn btn-texto" onClick={() => setCambiando(!cambiando)}>{usuario.nombre} · <span className="tenue">{usuario.puesto || usuario.rol}</span></button>
            {cambiando && <CambiarContrasena onCerrar={() => setCambiando(false)} />}
          </div>
          <Boton variante="sec" onClick={salir}>Salir</Boton>
        </header>
        <main className="contenido">
          <Routes>
            <Route path="/" element={<Inicio />} />
            <Route path="/ventas/pedidos" element={<Protegida permiso="ventas.consultar"><Pedidos /></Protegida>} />
            <Route path="/ventas/pedidos/nuevo" element={<Protegida permiso="ventas.crear"><NuevoPedido /></Protegida>} />
            <Route path="/ventas/pedidos/:id" element={<Protegida permiso="ventas.consultar"><DetallePedido /></Protegida>} />
            <Route path="/ventas/clientes" element={<Protegida permiso="ventas.consultar"><Clientes /></Protegida>} />
            <Route path="/ventas/facturas" element={<Protegida permiso="ventas.consultar"><Facturas /></Protegida>} />
            <Route path="/compras/ordenes" element={<Protegida permiso="compras.consultar"><OrdenesCompra /></Protegida>} />
            <Route path="/compras/ordenes/nueva" element={<Protegida permiso="compras.crear"><NuevaOrdenCompra /></Protegida>} />
            <Route path="/compras/ordenes/:id" element={<Protegida permiso="compras.consultar"><DetalleOrdenCompra /></Protegida>} />
            <Route path="/compras/requisiciones" element={<Protegida permiso="compras.requisitar"><Requisiciones /></Protegida>} />
            <Route path="/compras/proveedores" element={<Protegida permiso="compras.consultar"><Proveedores /></Protegida>} />
            <Route path="/inventario/existencias" element={<Protegida permiso="inventario.consultar"><Existencias /></Protegida>} />
            <Route path="/inventario/movimientos" element={<Protegida permiso="inventario.consultar"><Movimientos /></Protegida>} />
            <Route path="/inventario/productos" element={<Protegida permiso="inventario.consultar"><Productos /></Protegida>} />
            <Route path="/inventario/almacenes" element={<Protegida permiso="inventario.consultar"><Almacenes /></Protegida>} />
            <Route path="/contabilidad/polizas" element={<Protegida permiso="contabilidad.consultar"><Polizas /></Protegida>} />
            <Route path="/contabilidad/cxc" element={<Protegida permiso="contabilidad.consultar"><CuentasPorCobrar /></Protegida>} />
            <Route path="/contabilidad/cxp" element={<Protegida permiso="contabilidad.consultar"><CuentasPorPagar /></Protegida>} />
            <Route path="/contabilidad/cuentas" element={<Protegida permiso="contabilidad.consultar"><CuentasContables /></Protegida>} />
            <Route path="/rrhh/empleados" element={<Protegida permiso="rrhh.consultar"><Empleados /></Protegida>} />
            <Route path="/rrhh/asistencia" element={<Asistencia />} />
            <Route path="/rrhh/vacaciones" element={<Vacaciones />} />
            <Route path="/rrhh/nomina" element={<Protegida permiso="rrhh.consultar"><Nominas /></Protegida>} />
            <Route path="/reportes" element={<Protegida permiso="reportes.consultar"><Reportes /></Protegida>} />
            <Route path="/auditoria" element={<Protegida permiso="auditoria.consultar"><Auditoria /></Protegida>} />
            <Route path="/usuarios" element={<Protegida permiso="usuarios.consultar"><Usuarios /></Protegida>} />
            <Route path="/notificaciones" element={<Notificaciones onCambio={contar} />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function Raiz() {
  const { usuario } = useSesion()
  if (usuario === undefined) return <div className="cargando pantalla">Cargando…</div>
  return usuario ? <Armazon /> : <Login />
}

export default function App() {
  return (
    <BrowserRouter>
      <ProveedorSesion>
        <ProveedorAvisos>
          <Raiz />
        </ProveedorAvisos>
      </ProveedorSesion>
    </BrowserRouter>
  )
}
