import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Boton, Buscador, Encabezado, Entrada, ErrorCaja, Modal, Paginador, Tabla, Tarjeta, useAvisos, useEnvio, useListado, useOpciones } from '../componentes/ui'
import { api, dinero, fechaHora, numero } from '../lib/api'
import { useSesion } from '../lib/sesion'

export function Existencias() {
  const [params] = useSearchParams()
  const [bajo, setBajo] = useState(params.get('bajo_minimo') === '1')
  const almacenes = useOpciones('/almacenes', 'codigo')
  const [almacen, setAlmacen] = useState('')
  const listado = useListado('/existencias', {
    extra: { bajo_minimo: bajo || undefined }, filtrosFijos: almacen ? [`almacen_id:eq:${almacen}`] : [],
  })
  return (
    <>
      <Encabezado titulo="Existencias" descripcion="Existencia por producto y almacén (RF-07) con alertas de stock bajo (RF-08)." />
      <Tarjeta>
        <div className="barra">
          <Buscador onBuscar={listado.buscar} placeholder="Buscar por SKU o nombre…" />
          <select aria-label="Almacén" value={almacen} onChange={(e) => setAlmacen(e.target.value)}>
            <option value="">Todos los almacenes</option>
            {almacenes.map((a) => <option key={a.valor} value={a.valor}>{a.texto}</option>)}
          </select>
          <label className="check"><input type="checkbox" checked={bajo} onChange={(e) => setBajo(e.target.checked)} /> Solo bajo el mínimo</label>
        </div>
        <ErrorCaja error={listado.error} />
        <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
          { clave: 'sku', titulo: 'SKU', orden: 'sku', render: (f) => <code>{f.sku}</code> },
          { clave: 'nombre', titulo: 'Producto', orden: 'nombre' },
          { clave: 'almacen', titulo: 'Almacén', orden: 'almacen' },
          { clave: 'cantidad', titulo: 'Existencia', orden: 'cantidad', alinear: 'der', render: (f) => (
            <span className={f.bajo_minimo ? 'texto-alerta' : ''}>{f.bajo_minimo && <span aria-label="Bajo el mínimo">⚠ </span>}{numero(f.cantidad)}</span>) },
          { clave: 'stock_minimo', titulo: 'Mínimo', alinear: 'der', render: (f) => numero(f.stock_minimo) },
          { clave: 'valor', titulo: 'Valor', alinear: 'der', render: (f) => dinero(f.valor) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
    </>
  )
}

export function Movimientos() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const listado = useListado('/movimientos', { orden: '-fecha' })
  const productos = useOpciones('/productos', (p) => `${p.sku} — ${p.nombre}`)
  const almacenes = useOpciones('/almacenes', 'codigo')
  const [abierto, setAbierto] = useState(false)
  const [v, setV] = useState({ tipo: 'ENTRADA' })
  const envio = useEnvio()
  const cambiar = (n, x) => setV((s) => ({ ...s, [n]: x }))

  const guardar = async (e) => {
    e.preventDefault()
    const cuerpo = { producto_id: Number(v.producto_id) || null, almacen_id: Number(v.almacen_id) || null, tipo: v.tipo, motivo: v.motivo || '' }
    if (v.tipo === 'AJUSTE') cuerpo.cantidad_contada = v.cantidad_contada || null
    else cuerpo.cantidad = v.cantidad || null
    try {
      const m = await envio.enviar(() => api('/movimientos', { metodo: 'POST', cuerpo }))
      avisar(`Movimiento registrado. Existencia resultante: ${numero(m.existencia_resultante)}`)
      setAbierto(false); setV({ tipo: 'ENTRADA' }); listado.recargar()
    } catch { /* en formulario */ }
  }
  return (
    <>
      <Encabezado titulo="Movimientos de inventario" descripcion="Entradas, salidas y ajustes con su causa (RF-06).">
        {puede('inventario.movimientos') && <Boton onClick={() => { envio.limpiar(); setAbierto(true) }}>+ Registrar movimiento</Boton>}
      </Encabezado>
      <Tarjeta>
        <div className="barra">
          <select aria-label="Tipo" onChange={(e) => listado.filtrar(e.target.value ? [`tipo:eq:${e.target.value}`] : [])}>
            <option value="">Todos los tipos</option><option>ENTRADA</option><option>SALIDA</option><option>AJUSTE</option>
          </select>
        </div>
        <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
          { clave: 'fecha', titulo: 'Fecha', orden: 'fecha', render: (f) => fechaHora(f.fecha) },
          { clave: 'sku', titulo: 'SKU', render: (f) => <code>{f.sku}</code> },
          { clave: 'almacen', titulo: 'Almacén' },
          { clave: 'tipo', titulo: 'Tipo' },
          { clave: 'cantidad', titulo: 'Cantidad', alinear: 'der', render: (f) => (Number(f.cantidad) > 0 ? '+' : '') + numero(f.cantidad) },
          { clave: 'existencia_resultante', titulo: 'Resultante', alinear: 'der', render: (f) => numero(f.existencia_resultante) },
          { clave: 'motivo', titulo: 'Motivo' },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
      <Modal titulo="Registrar movimiento" abierto={abierto} onCerrar={() => setAbierto(false)}>
        <form className="formulario" onSubmit={guardar}>
          <div className="rejilla-form">
            <Entrada def={{ nombre: 'producto_id', etiqueta: 'Producto', tipo: 'select', opciones: productos, requerido: true, ancho: true }} valor={v.producto_id} onChange={cambiar} error={envio.errores.producto_id} />
            <Entrada def={{ nombre: 'almacen_id', etiqueta: 'Almacén', tipo: 'select', opciones: almacenes, requerido: true }} valor={v.almacen_id} onChange={cambiar} error={envio.errores.almacen_id} />
            <Entrada def={{ nombre: 'tipo', etiqueta: 'Tipo', tipo: 'select', requerido: true, opciones: [
              { valor: 'ENTRADA', texto: 'Entrada' }, { valor: 'SALIDA', texto: 'Salida' }, { valor: 'AJUSTE', texto: 'Ajuste por conteo físico' }] }}
                     valor={v.tipo} onChange={cambiar} error={envio.errores.tipo} />
            {v.tipo === 'AJUSTE'
              ? <Entrada def={{ nombre: 'cantidad_contada', etiqueta: 'Cantidad contada', tipo: 'number', requerido: true }} valor={v.cantidad_contada} onChange={cambiar} error={envio.errores.cantidad_contada} />
              : <Entrada def={{ nombre: 'cantidad', etiqueta: 'Cantidad', tipo: 'number', requerido: true }} valor={v.cantidad} onChange={cambiar} error={envio.errores.cantidad} />}
            <Entrada def={{ nombre: 'motivo', etiqueta: 'Motivo', requerido: true, ancho: true }} valor={v.motivo} onChange={cambiar} error={envio.errores.motivo} />
          </div>
          {envio.error && !Object.keys(envio.errores).length && <ErrorCaja error={envio.error} />}
          <div className="pie-form"><span className="espacio" />
            <Boton variante="sec" onClick={() => setAbierto(false)}>Cancelar</Boton>
            <button className="btn btn-primario" disabled={envio.enviando}>Registrar</button>
          </div>
        </form>
      </Modal>
    </>
  )
}
