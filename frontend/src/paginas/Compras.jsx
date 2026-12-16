import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Boton, Buscador, Campo, Encabezado, Entrada, ErrorCaja, Estado, Modal, Paginador, Tabla, Tarjeta, useAvisos, useEnvio, useListado, useOpciones } from '../componentes/ui'
import { api, dinero, fecha, fechaHora, numero } from '../lib/api'
import { useSesion } from '../lib/sesion'

const ESTADOS_OC = ['BORRADOR', 'APROBADA', 'RECIBIDA_PARCIAL', 'RECIBIDA', 'CANCELADA']

export function OrdenesCompra() {
  const { puede } = useSesion()
  const navegar = useNavigate()
  const listado = useListado('/ordenes-compra', { orden: '-id' })
  return (
    <>
      <Encabezado titulo="Órdenes de compra" descripcion="Creación, aprobación y seguimiento (RF-04).">
        {puede('compras.crear') && <Boton onClick={() => navegar('/compras/ordenes/nueva')}>+ Nueva orden</Boton>}
      </Encabezado>
      <Tarjeta>
        <div className="barra">
          <Buscador onBuscar={listado.buscar} placeholder="Buscar folio…" />
          <select aria-label="Estado" onChange={(e) => listado.filtrar(e.target.value ? [`estado:eq:${e.target.value}`] : [])}>
            <option value="">Todos los estados</option>
            {ESTADOS_OC.map((e) => <option key={e} value={e}>{e.replace('_', ' ').toLowerCase()}</option>)}
          </select>
        </div>
        <Tabla filas={listado.datos?.elementos} listado={listado} onFila={(f) => navegar(`/compras/ordenes/${f.id}`)} columnas={[
          { clave: 'folio', titulo: 'Folio', orden: 'id' },
          { clave: 'fecha', titulo: 'Fecha', orden: 'fecha', render: (f) => fecha(f.fecha) },
          { clave: 'proveedor', titulo: 'Proveedor', orden: 'proveedor' },
          { clave: 'almacen', titulo: 'Almacén' },
          { clave: 'estado', titulo: 'Estado', render: (f) => <Estado valor={f.estado} /> },
          { clave: 'total', titulo: 'Total', orden: 'total', alinear: 'der', render: (f) => dinero(f.total) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
    </>
  )
}

export function NuevaOrdenCompra() {
  const navegar = useNavigate()
  const proveedores = useOpciones('/proveedores', 'razon_social')
  const almacenes = useOpciones('/almacenes', (a) => `${a.codigo} — ${a.sede}`)
  const productos = useOpciones('/productos', (p) => `${p.sku} — ${p.nombre}`)
  const requisiciones = useOpciones('/requisiciones', (r) => `${r.folio}: ${numero(r.cantidad)} × ${r.sku}`, 'id', { f: 'estado:eq:APROBADA' })
  const [cab, setCab] = useState({})
  const [lineas, setLineas] = useState([{ producto_id: '', cantidad: '', costo_unitario: '' }])
  const [reqs, setReqs] = useState([])
  const envio = useEnvio()
  const avisar = useAvisos()

  const cambiarLinea = (i, campo, valor) => setLineas((ls) => ls.map((l, j) => {
    if (j !== i) return l
    const nueva = { ...l, [campo]: valor }
    if (campo === 'producto_id' && !l.costo_unitario) {
      const p = productos.find((x) => String(x.valor) === String(valor))?.dato
      if (p && Number(p.costo_promedio) > 0) nueva.costo_unitario = Number(p.costo_promedio).toFixed(2)
    }
    return nueva
  }))
  const agregarRequisicion = (id) => {
    const r = requisiciones.find((x) => String(x.valor) === String(id))?.dato
    if (!r || reqs.includes(r.id)) return
    setReqs([...reqs, r.id])
    setLineas((ls) => [...ls.filter((l) => l.producto_id), { producto_id: String(r.producto_id), cantidad: r.cantidad, costo_unitario: '' }])
  }
  const subtotal = lineas.reduce((s, l) => s + (Number(l.cantidad) || 0) * (Number(l.costo_unitario) || 0), 0)

  const guardar = async (e) => {
    e.preventDefault()
    try {
      const oc = await envio.enviar(() => api('/ordenes-compra', { metodo: 'POST', cuerpo: {
        proveedor_id: Number(cab.proveedor_id) || null, almacen_id: Number(cab.almacen_id) || null,
        fecha_entrega_estimada: cab.fecha_entrega_estimada || null, notas: cab.notas || null, requisiciones: reqs,
        detalles: lineas.filter((l) => l.producto_id).map((l) => ({ producto_id: Number(l.producto_id), cantidad: l.cantidad || null, costo_unitario: l.costo_unitario || null })),
      } }))
      avisar(`Orden ${oc.folio} creada en borrador`)
      navegar(`/compras/ordenes/${oc.id}`)
    } catch { /* mostrado */ }
  }
  const ce = (n, v) => setCab((c) => ({ ...c, [n]: v }))
  return (
    <form onSubmit={guardar}>
      <Encabezado titulo="Nueva orden de compra">
        <Link className="btn btn-sec" to="/compras/ordenes">Cancelar</Link>
        <button className="btn btn-primario" disabled={envio.enviando}>Guardar en borrador</button>
      </Encabezado>
      <ErrorCaja error={envio.error} />
      <Tarjeta titulo="Datos generales">
        <div className="rejilla-form">
          <Entrada def={{ nombre: 'proveedor_id', etiqueta: 'Proveedor', tipo: 'select', opciones: proveedores, requerido: true }} valor={cab.proveedor_id} onChange={ce} error={envio.errores.proveedor_id} />
          <Entrada def={{ nombre: 'almacen_id', etiqueta: 'Almacén destino', tipo: 'select', opciones: almacenes, requerido: true }} valor={cab.almacen_id} onChange={ce} error={envio.errores.almacen_id} />
          <Entrada def={{ nombre: 'fecha_entrega_estimada', etiqueta: 'Entrega estimada', tipo: 'date' }} valor={cab.fecha_entrega_estimada} onChange={ce} />
          {requisiciones.length > 0 && (
            <Campo etiqueta="Agregar requisición aprobada">
              {(id) => <select id={id} value="" onChange={(e) => agregarRequisicion(e.target.value)}>
                <option value="">— Seleccione —</option>
                {requisiciones.filter((r) => !reqs.includes(r.valor)).map((r) => <option key={r.valor} value={r.valor}>{r.texto}</option>)}
              </select>}
            </Campo>
          )}
          <Entrada def={{ nombre: 'notas', etiqueta: 'Notas', tipo: 'textarea', ancho: true }} valor={cab.notas} onChange={ce} />
        </div>
      </Tarjeta>
      <Tarjeta titulo="Productos" acciones={<Boton variante="sec" onClick={() => setLineas([...lineas, { producto_id: '', cantidad: '', costo_unitario: '' }])}>+ Línea</Boton>}>
        <LineasEditor lineas={lineas} productos={productos} errores={envio.errores} onCambio={cambiarLinea}
                      onQuitar={(i) => setLineas(lineas.filter((_, j) => j !== i))} extra={{ clave: 'costo_unitario', titulo: 'Costo unitario' }}
                      importe={(l) => (Number(l.cantidad) || 0) * (Number(l.costo_unitario) || 0)} />
        <div className="totales"><span>Subtotal</span><strong>{dinero(subtotal)}</strong><span>IVA 16 %</span><strong>{dinero(subtotal * 0.16)}</strong><span>Total</span><strong>{dinero(subtotal * 1.16)}</strong></div>
      </Tarjeta>
    </form>
  )
}

// Editor de líneas reutilizado por compras y ventas
export function LineasEditor({ lineas, productos, errores, onCambio, onQuitar, extra, importe }) {
  return (
    <div className="tabla-cont">
      <table className="tabla lineas">
        <thead><tr><th>Producto</th><th className="der">Cantidad</th><th className="der">{extra.titulo}</th><th className="der">Importe</th><th /></tr></thead>
        <tbody>
          {lineas.map((l, i) => (
            <tr key={i}>
              <td>
                <select aria-label={`Producto línea ${i + 1}`} value={l.producto_id} onChange={(e) => onCambio(i, 'producto_id', e.target.value)}>
                  <option value="">— Producto —</option>
                  {productos.map((p) => <option key={p.valor} value={p.valor}>{p.texto}</option>)}
                </select>
                {errores[`detalles[${i}].producto_id`] || errores[`lineas[${i}].producto_id`]
                  ? <small className="msg-error">{errores[`detalles[${i}].producto_id`] || errores[`lineas[${i}].producto_id`]}</small> : null}
              </td>
              <td className="der">
                <input aria-label={`Cantidad línea ${i + 1}`} type="number" min="0" step="any" className="corto" value={l.cantidad} onChange={(e) => onCambio(i, 'cantidad', e.target.value)} />
                {(errores[`detalles[${i}].cantidad`] || errores[`lineas[${i}].cantidad`]) && <small className="msg-error">{errores[`detalles[${i}].cantidad`] || errores[`lineas[${i}].cantidad`]}</small>}
              </td>
              <td className="der">
                <input aria-label={`${extra.titulo} línea ${i + 1}`} type="number" min="0" step="any" className="corto" value={l[extra.clave]} onChange={(e) => onCambio(i, extra.clave, e.target.value)} />
                {(errores[`detalles[${i}].${extra.clave}`] || errores[`lineas[${i}].${extra.clave}`]) && <small className="msg-error">{errores[`detalles[${i}].${extra.clave}`] || errores[`lineas[${i}].${extra.clave}`]}</small>}
              </td>
              <td className="der num">{dinero(importe(l))}</td>
              <td><button type="button" className="btn btn-icono" aria-label={`Quitar línea ${i + 1}`} onClick={() => onQuitar(i)} disabled={lineas.length === 1}>✕</button></td>
            </tr>
          ))}
        </tbody>
      </table>
      {(errores.detalles || errores.lineas) && <small className="msg-error">{errores.detalles || errores.lineas}</small>}
    </div>
  )
}

export function DetalleOrdenCompra() {
  const { id } = useParams()
  const { puede } = useSesion()
  const avisar = useAvisos()
  const [oc, setOc] = useState(null)
  const [recepciones, setRecepciones] = useState([])
  const [error, setError] = useState(null)
  const [recibiendo, setRecibiendo] = useState(false)
  const [cantidades, setCantidades] = useState({})
  const envio = useEnvio()

  const cargar = () => {
    api(`/ordenes-compra/${id}`).then(setOc).catch(setError)
    api(`/ordenes-compra/${id}/recepciones`).then(setRecepciones).catch(() => {})
  }
  useEffect(cargar, [id])

  const accion = async (ruta, cuerpo, mensaje) => {
    try { await envio.enviar(() => api(`/ordenes-compra/${id}/${ruta}`, { metodo: 'POST', cuerpo })); avisar(mensaje); cargar() } catch { /* mostrado */ }
  }
  const abrirRecepcion = () => {
    envio.limpiar()
    setCantidades(Object.fromEntries(oc.detalles.map((d) => [d.id, String(Number(d.pendiente))])))
    setRecibiendo(true)
  }
  const recibir = async (e) => {
    e.preventDefault()
    const lineas = Object.entries(cantidades).filter(([, c]) => Number(c) > 0).map(([d, c]) => ({ detalle_oc_id: Number(d), cantidad: c }))
    try {
      const r = await envio.enviar(() => api(`/ordenes-compra/${id}/recepciones`, { metodo: 'POST', cuerpo: { lineas } }))
      avisar(`Recepción ${r.folio} registrada; existencias y cuenta por pagar actualizadas`)
      setRecibiendo(false); cargar()
    } catch { /* mostrado */ }
  }

  if (error) return <ErrorCaja error={error} />
  if (!oc) return <div className="cargando">Cargando…</div>
  const pendiente = ['APROBADA', 'RECIBIDA_PARCIAL'].includes(oc.estado)
  return (
    <>
      <Encabezado titulo={`Orden ${oc.folio}`} descripcion={`${oc.proveedor} · ${oc.almacen} · ${fecha(oc.fecha)}`}>
        <Estado valor={oc.estado} />
        {oc.estado === 'BORRADOR' && puede('compras.aprobar') && <Boton onClick={() => accion('aprobar', undefined, 'Orden aprobada')}>Aprobar</Boton>}
        {pendiente && puede('compras.recibir') && <Boton onClick={abrirRecepcion}>Registrar recepción</Boton>}
        {['BORRADOR', 'APROBADA'].includes(oc.estado) && puede('compras.aprobar') && (
          <Boton variante="peligro" onClick={() => { const m = window.prompt('Motivo de la cancelación'); if (m) accion('cancelar', { motivo: m }, 'Orden cancelada') }}>Cancelar</Boton>)}
      </Encabezado>
      {!recibiendo && <ErrorCaja error={envio.error} />}
      <Tarjeta titulo="Productos">
        <Tabla filas={oc.detalles} columnas={[
          { clave: 'sku', titulo: 'SKU', render: (f) => <code>{f.sku}</code> }, { clave: 'producto', titulo: 'Producto' },
          { clave: 'cantidad', titulo: 'Ordenado', alinear: 'der', render: (f) => numero(f.cantidad) },
          { clave: 'cantidad_recibida', titulo: 'Recibido', alinear: 'der', render: (f) => numero(f.cantidad_recibida) },
          { clave: 'pendiente', titulo: 'Pendiente', alinear: 'der', render: (f) => numero(f.pendiente) },
          { clave: 'costo_unitario', titulo: 'Costo', alinear: 'der', render: (f) => dinero(f.costo_unitario) },
          { clave: 'importe', titulo: 'Importe', alinear: 'der', render: (f) => dinero(f.importe) },
        ]} />
        <div className="totales"><span>Subtotal</span><strong>{dinero(oc.subtotal)}</strong><span>IVA</span><strong>{dinero(oc.impuestos)}</strong><span>Total</span><strong>{dinero(oc.total)}</strong></div>
        {oc.notas && <p className="tenue pre">{oc.notas}</p>}
      </Tarjeta>
      <Tarjeta titulo="Recepciones">
        <Tabla filas={recepciones} vacio="Aún no se recibe mercancía" columnas={[
          { clave: 'folio', titulo: 'Folio' }, { clave: 'fecha', titulo: 'Fecha', render: (f) => fechaHora(f.fecha) },
          { clave: 'detalles', titulo: 'Productos', render: (f) => f.detalles.map((d) => `${numero(d.cantidad)} × ${d.sku}`).join(', ') },
          { clave: 'total', titulo: 'Total con IVA', alinear: 'der', render: (f) => dinero(f.total) },
        ]} />
      </Tarjeta>
      <Modal titulo={`Recepción de ${oc.folio}`} abierto={recibiendo} onCerrar={() => setRecibiendo(false)}>
        <form className="formulario" onSubmit={recibir}>
          <p className="tenue">Capture las cantidades recibidas. No pueden superar lo pendiente.</p>
          <table className="tabla">
            <thead><tr><th>Producto</th><th className="der">Pendiente</th><th className="der">Recibido</th></tr></thead>
            <tbody>{oc.detalles.filter((d) => Number(d.pendiente) > 0).map((d, i) => (
              <tr key={d.id}><td><code>{d.sku}</code> {d.producto}</td><td className="der num">{numero(d.pendiente)}</td>
                <td className="der"><input type="number" min="0" step="any" className="corto" aria-label={`Recibido ${d.sku}`} value={cantidades[d.id] ?? ''}
                                           onChange={(e) => setCantidades({ ...cantidades, [d.id]: e.target.value })} />
                  {envio.errores[`lineas[${i}].cantidad`] && <small className="msg-error">{envio.errores[`lineas[${i}].cantidad`]}</small>}</td></tr>
            ))}</tbody>
          </table>
          <ErrorCaja error={envio.error} />
          <div className="pie-form"><span className="espacio" /><Boton variante="sec" onClick={() => setRecibiendo(false)}>Cancelar</Boton>
            <button className="btn btn-primario" disabled={envio.enviando}>Confirmar recepción</button></div>
        </form>
      </Modal>
    </>
  )
}

export function Requisiciones() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const listado = useListado('/requisiciones', { orden: '-id' })
  const productos = useOpciones('/productos', (p) => `${p.sku} — ${p.nombre}`)
  const [abierto, setAbierto] = useState(false)
  const [v, setV] = useState({})
  const envio = useEnvio()
  const resolver = async (r, aprobar) => {
    try { await api(`/requisiciones/${r.id}/${aprobar ? 'aprobar' : 'rechazar'}`, { metodo: 'POST' }); avisar(`Requisición ${aprobar ? 'aprobada' : 'rechazada'}`); listado.recargar() }
    catch (e) { avisar(e.message, 'error') }
  }
  const crear = async (e) => {
    e.preventDefault()
    try {
      await envio.enviar(() => api('/requisiciones', { metodo: 'POST', cuerpo: { producto_id: Number(v.producto_id) || null, cantidad: v.cantidad || null, justificacion: v.justificacion || '' } }))
      avisar('Requisición enviada a Compras'); setAbierto(false); setV({}); listado.recargar()
    } catch { /* mostrado */ }
  }
  const cv = (n, x) => setV((s) => ({ ...s, [n]: x }))
  return (
    <>
      <Encabezado titulo="Requisiciones" descripcion="Solicitudes internas de compra.">
        {puede('compras.requisitar') && <Boton onClick={() => { envio.limpiar(); setAbierto(true) }}>+ Nueva requisición</Boton>}
      </Encabezado>
      <Tarjeta>
        <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
          { clave: 'folio', titulo: 'Folio', orden: 'id' }, { clave: 'creado_en', titulo: 'Fecha', render: (f) => fecha(f.creado_en) },
          { clave: 'producto', titulo: 'Producto', render: (f) => <><code>{f.sku}</code> {f.producto}</> },
          { clave: 'cantidad', titulo: 'Cantidad', alinear: 'der', render: (f) => numero(f.cantidad) },
          { clave: 'solicitante', titulo: 'Solicitante' }, { clave: 'justificacion', titulo: 'Justificación' },
          { clave: 'estado', titulo: 'Estado', render: (f) => <Estado valor={f.estado} /> },
          { clave: 'acc', titulo: '', render: (f) => f.estado === 'PENDIENTE' && puede('compras.aprobar') ? (
            <span className="acciones-fila"><Boton variante="sec" onClick={() => resolver(f, true)}>Aprobar</Boton><Boton variante="texto" onClick={() => resolver(f, false)}>Rechazar</Boton></span>) : null },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
      <Modal titulo="Nueva requisición" abierto={abierto} onCerrar={() => setAbierto(false)}>
        <form className="formulario" onSubmit={crear}>
          <div className="rejilla-form">
            <Entrada def={{ nombre: 'producto_id', etiqueta: 'Producto', tipo: 'select', opciones: productos, requerido: true, ancho: true }} valor={v.producto_id} onChange={cv} error={envio.errores.producto_id} />
            <Entrada def={{ nombre: 'cantidad', etiqueta: 'Cantidad', tipo: 'number', requerido: true }} valor={v.cantidad} onChange={cv} error={envio.errores.cantidad} />
            <Entrada def={{ nombre: 'justificacion', etiqueta: 'Justificación', requerido: true, ancho: true }} valor={v.justificacion} onChange={cv} error={envio.errores.justificacion} />
          </div>
          <div className="pie-form"><span className="espacio" /><Boton variante="sec" onClick={() => setAbierto(false)}>Cancelar</Boton><button className="btn btn-primario" disabled={envio.enviando}>Enviar</button></div>
        </form>
      </Modal>
    </>
  )
}
