import { useEffect, useState } from 'react'
import { Boton, Campo, Encabezado, ErrorCaja, Estado, Tabla, Tarjeta, useAvisos, useOpciones } from '../componentes/ui'
import { api, descargar, dinero, fecha, fechaHora, numero } from '../lib/api'
import { useSesion } from '../lib/sesion'

const formatear = (v, tipo) => {
  if (v === null || v === undefined || v === '') return '—'
  if (tipo === 'dinero') return dinero(v)
  if (tipo === 'cantidad' || tipo === 'entero') return numero(v)
  if (tipo === 'fecha') return fecha(v)
  if (tipo === 'porcentaje') return `${numero(v)} %`
  return v
}

export default function Reportes() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const [catalogo, setCatalogo] = useState([])
  const [sel, setSel] = useState(null)
  const [params, setParams] = useState({})
  const [resultado, setResultado] = useState(null)
  const [error, setError] = useState(null)
  const [cargando, setCargando] = useState(false)
  const [archivos, setArchivos] = useState([])
  const almacenes = useOpciones('/almacenes', (a) => `${a.codigo} — ${a.sede}`)

  const cargarArchivos = () => api('/reportes/archivos').then(setArchivos).catch(() => {})
  useEffect(() => { api('/reportes').then(setCatalogo).catch(setError); cargarArchivos() }, [])

  const elegir = (d) => {
    setSel(d); setResultado(null); setError(null)
    setParams(Object.fromEntries(d.parametros.map((p) => [p.nombre, p.defecto ?? ''])))
  }
  const generar = async (e) => {
    e?.preventDefault()
    setCargando(true); setError(null)
    try {
      const r = await api(`/reportes/${sel.id}`, { params })
      if (r.archivo_id) { avisar(r.detalle); cargarArchivos() } else setResultado(r)
    } catch (err) { setError(err) } finally { setCargando(false) }
  }
  const exportar = async (formato) => {
    try {
      const r = await descargar(`/reportes/${sel.id}`, { ...params, formato })
      if (r?.archivo_id) { avisar(r.detalle); cargarArchivos() }
    } catch (err) { setError(err) }
  }
  const programar = async () => {
    const frecuencia = window.prompt('Frecuencia: DIARIA, SEMANAL o MENSUAL', 'SEMANAL')?.toUpperCase()
    if (!frecuencia) return
    try {
      await api('/reportes/programados', { metodo: 'POST', cuerpo: { reporte_id: sel.id, parametros: params, frecuencia, formato: 'pdf' } })
      avisar('Reporte programado; recibirá un aviso cuando se genere')
    } catch (err) { setError(err) }
  }

  const modulos = [...new Set(catalogo.map((d) => d.modulo))]
  return (
    <>
      <Encabezado titulo="Reportes" descripcion="Reportes de compras, ventas, inventario, finanzas y personal (RF-12). Exportables a PDF, Excel o CSV." />
      <div className="reportes">
        <Tarjeta titulo="Disponibles para su rol" className="lista-reportes">
          {modulos.map((m) => (
            <div key={m}>
              <h3>{m}</h3>
              <ul>{catalogo.filter((d) => d.modulo === m).map((d) => (
                <li key={d.id}><button type="button" className={`enlace-reporte ${sel?.id === d.id ? 'activo' : ''}`} onClick={() => elegir(d)}>{d.nombre}</button></li>
              ))}</ul>
            </div>
          ))}
          {archivos.length > 0 && <>
            <h3>Generados en segundo plano</h3>
            <ul className="archivos">{archivos.slice(0, 8).map((a) => (
              <li key={a.id}>
                {a.estado === 'LISTO'
                  ? <button type="button" className="enlace-reporte" onClick={() => descargar(`/reportes/archivos/${a.id}`)}>{a.nombre_archivo}</button>
                  : <span>{a.nombre_archivo}</span>} <Estado valor={a.estado} />
                <small className="tenue"> {fechaHora(a.creado_en)}</small>
              </li>))}</ul>
          </>}
        </Tarjeta>
        <div>
          {!sel && <Tarjeta><p className="tenue">Seleccione un reporte.</p></Tarjeta>}
          {sel && (
            <Tarjeta titulo={sel.nombre}>
              <p className="tenue">{sel.descripcion}</p>
              <form className="barra parametros" onSubmit={generar}>
                {sel.parametros.map((p) => (
                  <Campo key={p.nombre} etiqueta={p.etiqueta.replace(' (opcional)', '')}>
                    {(id) => p.nombre === 'almacen_id'
                      ? <select id={id} value={params[p.nombre] ?? ''} onChange={(e) => setParams({ ...params, [p.nombre]: e.target.value })}>
                          <option value="">Todos</option>{almacenes.map((a) => <option key={a.valor} value={a.valor}>{a.texto}</option>)}</select>
                      : p.opciones
                      ? <select id={id} value={params[p.nombre] ?? ''} onChange={(e) => setParams({ ...params, [p.nombre]: e.target.value })}>
                          {p.opciones.map((o) => <option key={o} value={o}>{{ day: 'Día', week: 'Semana', month: 'Mes' }[o] || o}</option>)}</select>
                      : <input id={id} type={p.tipo === 'fecha' ? 'date' : p.tipo === 'entero' ? 'number' : 'text'} value={params[p.nombre] ?? ''}
                               onChange={(e) => setParams({ ...params, [p.nombre]: e.target.value })} />}
                  </Campo>
                ))}
                <button className="btn btn-primario" disabled={cargando}>{cargando ? 'Generando…' : 'Ver reporte'}</button>
                <Boton variante="sec" onClick={() => exportar('pdf')}>PDF</Boton>
                <Boton variante="sec" onClick={() => exportar('xlsx')}>Excel</Boton>
                <Boton variante="sec" onClick={() => exportar('csv')}>CSV</Boton>
                {puede('reportes.programar') && <Boton variante="texto" onClick={programar}>Programar…</Boton>}
              </form>
              <ErrorCaja error={error} />
              {resultado && (
                <>
                  <Tabla filas={resultado.filas} vacio="El reporte no tiene resultados para estos parámetros"
                         columnas={sel.columnas.map((c) => ({ clave: c.clave, titulo: c.etiqueta,
                           alinear: ['dinero', 'cantidad', 'entero', 'porcentaje'].includes(c.tipo) ? 'der' : undefined,
                           render: (f) => formatear(f[c.clave], c.tipo) }))} />
                  {Object.keys(resultado.totales).length > 0 && resultado.filas.length > 0 && (
                    <div className="totales">{sel.columnas.filter((c) => c.clave in resultado.totales).map((c) => (
                      <span key={c.clave} className="par"><span>{c.etiqueta}</span><strong>{formatear(resultado.totales[c.clave], c.tipo)}</strong></span>))}</div>
                  )}
                  <p className="tenue">Generado {fechaHora(resultado.generado_en)} · {resultado.filas.length} filas</p>
                </>
              )}
            </Tarjeta>
          )}
        </div>
      </div>
    </>
  )
}
