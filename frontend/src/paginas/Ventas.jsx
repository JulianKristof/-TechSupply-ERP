import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Boton, Buscador, Encabezado, Entrada, ErrorCaja, Estado, Paginador, Tabla, Tarjeta, useAvisos, useEnvio, useListado, useOpciones } from '../componentes/ui'
import { api, claveIdempotencia, dinero, fecha, numero } from '../lib/api'
import { useSesion } from '../lib/sesion'
import { LineasEditor } from './Compras'

export function Pedidos() {
  const { puede } = useSesion()
  const navegar = useNavigate()
  const listado = useListado('/pedidos', { orden: '-id' })
  return (
    <>
      <Encabezado titulo="Pedidos de venta" descripcion="Registro de pedidos y seguimiento de su estado (RF-09).">
        {puede('ventas.crear') && <Boton onClick={() => navegar('/ventas/pedidos/nuevo')}>+ Nuevo pedido</Boton>}
      </Encabezado>
      <Tarjeta>
        <div className="barra">
          <Buscador onBuscar={listado.buscar} placeholder="Buscar folio…" />
          <select aria-label="Estado" onChange={(e) => listado.filtrar(e.target.value ? [`estado:eq:${e.target.value}`] : [])}>
            <option value="">Todos los estados</option><option value="CONFIRMADA">confirmada</option>
            <option value="FACTURADA">facturada</option><option value="CANCELADA">cancelada</option>
          </select>
        </div>
        <Tabla filas={listado.datos?.elementos} listado={listado} onFila={(f) => navegar(`/ventas/pedidos/${f.id}`)} columnas={[
          { clave: 'folio', titulo: 'Folio', orden: 'id' }, { clave: 'fecha', titulo: 'Fecha', orden: 'fecha', render: (f) => fecha(f.fecha) },
          { clave: 'cliente', titulo: 'Cliente', orden: 'cliente' }, { clave: 'almacen', titulo: 'Almacén' },
          { clave: 'vendedor', titulo: 'Vendedor' }, { clave: 'estado', titulo: 'Estado', render: (f) => <Estado valor={f.estado} /> },
          { clave: 'total', titulo: 'Total', orden: 'total', alinear: 'der', render: (f) => dinero(f.total) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
    </>
  )
}

export function NuevoPedido() {
  const navegar = useNavigate()
  const avisar = useAvisos()
  const clientes = useOpciones('/clientes', (c) => `${c.nombre} (${c.rfc})`)
  const almacenes = useOpciones('/almacenes', (a) => `${a.codigo} — ${a.sede}`)
  const productos = useOpciones('/productos', (p) => `${p.sku} — ${p.nombre} · ${dinero(p.precio_venta)}`)
  const [cab, setCab] = useState({})
  const [lineas, setLineas] = useState([{ producto_id: '', cantidad: '1', descuento_pct: '0' }])
  const [cotizacion, setCotizacion] = useState(null)
  const [credito, setCredito] = useState(null)
  const [disponibles, setDisponibles] = useState({})
  const clave = useMemo(() => claveIdempotencia(), []) // una clave por formulario: doble clic = mismo pedido
  const envio = useEnvio()

  const cuerpo = () => ({
    cliente_id: Number(cab.cliente_id) || null, almacen_id: Number(cab.almacen_id) || null, notas: cab.notas || null,
    lineas: lineas.filter((l) => l.producto_id).map((l) => ({ producto_id: Number(l.producto_id), cantidad: l.cantidad || null,
                                                             descuento_pct: String((Number(l.descuento_pct) || 0) / 100) })),
  })

  // Cálculo de importes, descuentos e impuestos en el servidor (RF-10)
  useEffect(() => {
    const c = cuerpo()
    if (!c.cliente_id || !c.almacen_id || !c.lineas.length) { setCotizacion(null); return }
    const t = setTimeout(() => api('/pedidos/cotizar', { metodo: 'POST', cuerpo: c }).then(setCotizacion).catch(() => setCotizacion(null)), 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify([cab, lineas])])

  useEffect(() => {
    if (cab.cliente_id) api(`/clientes/${cab.cliente_id}/credito`).then(setCredito).catch(() => setCredito(null))
  }, [cab.cliente_id])

  const cambiarLinea = (i, campo, valor) => {
    setLineas((ls) => ls.map((l, j) => (j === i ? { ...l, [campo]: valor } : l)))
    if (campo === 'producto_id' && valor && !disponibles[valor])
      api(`/productos/${valor}/disponibilidad`).then((d) => setDisponibles((x) => ({ ...x, [valor]: d }))).catch(() => {})
  }
  const confirmar = async (e) => {
    e.preventDefault()
    try {
      const p = await envio.enviar(() => api('/pedidos', { metodo: 'POST', cuerpo: cuerpo(), idempotencia: clave }))
      avisar(`Pedido ${p.folio} confirmado`)
      navegar(`/ventas/pedidos/${p.id}`)
    } catch { /* mostrado */ }
  }
  const ce = (n, v) => setCab((c) => ({ ...c, [n]: v }))
  const importeLinea = (l) => cotizacion?.lineas.find((x) => String(x.producto_id) === String(l.producto_id))?.importe ?? 0

  return (
    <form onSubmit={confirmar}>
      <Encabezado titulo="Nuevo pedido" descripcion="Escenario 1: la existencia se valida y descuenta en una sola transacción.">
        <Link className="btn btn-sec" to="/ventas/pedidos">Cancelar</Link>
        <button className="btn btn-primario" disabled={envio.enviando}>{envio.enviando ? 'Confirmando…' : 'Confirmar pedido'}</button>
      </Encabezado>
      <ErrorCaja error={envio.error} />
      <Tarjeta titulo="Cliente y almacén">
        <div className="rejilla-form">
          <Entrada def={{ nombre: 'cliente_id', etiqueta: 'Cliente', tipo: 'select', opciones: clientes, requerido: true }} valor={cab.cliente_id} onChange={ce} error={envio.errores.cliente_id} />
          <Entrada def={{ nombre: 'almacen_id', etiqueta: 'Surtir desde', tipo: 'select', opciones: almacenes, requerido: true }} valor={cab.almacen_id} onChange={ce} error={envio.errores.almacen_id} />
          {credito && <div className="dato-credito">{credito.dias_credito > 0
            ? <>Crédito disponible: <strong>{dinero(credito.disponible)}</strong> de {dinero(credito.limite_credito)} · {credito.dias_credito} días</>
            : 'Cliente de contado'}</div>}
          <Entrada def={{ nombre: 'notas', etiqueta: 'Notas', tipo: 'textarea', ancho: true }} valor={cab.notas} onChange={ce} />
        </div>
      </Tarjeta>
      <Tarjeta titulo="Productos" acciones={<Boton variante="sec" onClick={() => setLineas([...lineas, { producto_id: '', cantidad: '1', descuento_pct: '0' }])}>+ Línea</Boton>}>
        <LineasEditor lineas={lineas} productos={productos} errores={envio.errores} onCambio={cambiarLinea}
                      onQuitar={(i) => setLineas(lineas.filter((_, j) => j !== i))}
                      extra={{ clave: 'descuento_pct', titulo: 'Descuento %' }} importe={importeLinea} />
        {lineas.some((l) => disponibles[l.producto_id]) && (
          <ul className="disponibilidad">
            {lineas.filter((l) => disponibles[l.producto_id]).map((l, i) => {
              const d = disponibles[l.producto_id]
              const aqui = d.por_almacen.find((a) => String(a.almacen_id) === String(cab.almacen_id))
              return <li key={i}><code>{d.sku}</code>: {aqui ? <>{numero(aqui.cantidad)} en este almacén · </> : null}{numero(d.total)} en total
                ({d.por_almacen.map((a) => `${a.codigo} ${numero(a.cantidad)}`).join(', ')})</li>
            })}
          </ul>
        )}
        <div className="totales">
          <span>Subtotal</span><strong>{dinero(cotizacion?.subtotal ?? 0)}</strong>
          <span>Descuento</span><strong>−{dinero(cotizacion?.descuento ?? 0)}</strong>
          <span>IVA {Number(cotizacion?.iva_tasa ?? 0.16) * 100} %</span><strong>{dinero(cotizacion?.impuestos ?? 0)}</strong>
          <span>Total</span><strong className="grande">{dinero(cotizacion?.total ?? 0)}</strong>
        </div>
      </Tarjeta>
    </form>
  )
}

export function DetallePedido() {
  const { id } = useParams()
  const { puede } = useSesion()
  const avisar = useAvisos()
  const [p, setP] = useState(null)
  const [error, setError] = useState(null)
  const cargar = () => api(`/pedidos/${id}`).then(setP).catch(setError)
  useEffect(() => { cargar() }, [id]) // eslint-disable-line react-hooks/exhaustive-deps
  const accion = async (ruta, cuerpo, msj) => {
    try { await api(`/pedidos/${id}/${ruta}`, { metodo: 'POST', cuerpo }); avisar(msj); cargar() } catch (e) { setError(e) }
  }
  if (!p) return error ? <ErrorCaja error={error} /> : <div className="cargando">Cargando…</div>
  return (
    <>
      <Encabezado titulo={`Pedido ${p.folio}`} descripcion={`${p.cliente} · ${p.almacen} · ${fecha(p.fecha)} · vendedor: ${p.vendedor || '—'}`}>
        <Estado valor={p.estado} />
        {p.estado === 'CONFIRMADA' && puede('ventas.facturar') && <Boton onClick={() => accion('facturar', undefined, 'Factura emitida')}>Facturar</Boton>}
        {p.estado !== 'CANCELADA' && puede('ventas.cancelar') && (
          <Boton variante="peligro" onClick={() => { const m = window.prompt('Motivo de la cancelación'); if (m) accion('cancelar', { motivo: m }, 'Pedido cancelado; existencias devueltas') }}>Cancelar</Boton>)}
      </Encabezado>
      <ErrorCaja error={error} />
      <Tarjeta titulo="Detalle">
        <Tabla filas={p.detalles} columnas={[
          { clave: 'sku', titulo: 'SKU', render: (f) => <code>{f.sku}</code> }, { clave: 'producto', titulo: 'Producto' },
          { clave: 'cantidad', titulo: 'Cantidad', alinear: 'der', render: (f) => numero(f.cantidad) },
          { clave: 'precio_unitario', titulo: 'Precio', alinear: 'der', render: (f) => dinero(f.precio_unitario) },
          { clave: 'descuento_pct', titulo: 'Desc.', alinear: 'der', render: (f) => `${(Number(f.descuento_pct) * 100).toFixed(0)} %` },
          { clave: 'importe', titulo: 'Importe', alinear: 'der', render: (f) => dinero(f.importe) },
        ]} />
        <div className="totales">
          <span>Subtotal</span><strong>{dinero(p.subtotal)}</strong><span>Descuento</span><strong>−{dinero(p.descuento)}</strong>
          <span>IVA</span><strong>{dinero(p.impuestos)}</strong><span>Total</span><strong className="grande">{dinero(p.total)}</strong>
        </div>
        {p.notas && <p className="tenue pre">{p.notas}</p>}
      </Tarjeta>
    </>
  )
}

export function Facturas() {
  const listado = useListado('/facturas', { orden: '-id' })
  return (
    <>
      <Encabezado titulo="Facturas" descripcion="Facturas emitidas a partir de pedidos confirmados." />
      <Tarjeta>
        <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
          { clave: 'folio', titulo: 'Folio', orden: 'id' }, { clave: 'fecha', titulo: 'Fecha', render: (f) => fecha(f.fecha) },
          { clave: 'pedido', titulo: 'Pedido', render: (f) => <Link to={`/ventas/pedidos/${f.orden_venta_id}`}>{f.pedido}</Link> },
          { clave: 'cliente', titulo: 'Cliente' }, { clave: 'estado', titulo: 'Estado', render: (f) => <Estado valor={f.estado} /> },
          { clave: 'total', titulo: 'Total', alinear: 'der', render: (f) => dinero(f.total) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
    </>
  )
}
