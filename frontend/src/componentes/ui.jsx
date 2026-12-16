// Componentes de interfaz reutilizables (contraparte visual de los componentes shared del backend).
import { createContext, useCallback, useContext, useEffect, useId, useRef, useState } from 'react'
import { api, ErrorApi } from '../lib/api'

// ---------------------------------------------------------------- avisos (toasts)
const CtxAvisos = createContext(() => {})
export function ProveedorAvisos({ children }) {
  const [avisos, setAvisos] = useState([])
  const avisar = useCallback((texto, tipo = 'ok') => {
    const id = Math.random()
    setAvisos((a) => [...a, { id, texto, tipo }])
    setTimeout(() => setAvisos((a) => a.filter((x) => x.id !== id)), 4500)
  }, [])
  return (
    <CtxAvisos.Provider value={avisar}>
      {children}
      <div className="avisos" role="status" aria-live="polite">
        {avisos.map((a) => <div key={a.id} className={`aviso aviso-${a.tipo}`}>{a.texto}</div>)}
      </div>
    </CtxAvisos.Provider>
  )
}
export const useAvisos = () => useContext(CtxAvisos)

// ---------------------------------------------------------------- estructura
export function Encabezado({ titulo, descripcion, children }) {
  return (
    <header className="encabezado">
      <div>
        <h1>{titulo}</h1>
        {descripcion && <p className="tenue">{descripcion}</p>}
      </div>
      <div className="acciones">{children}</div>
    </header>
  )
}

export function Tarjeta({ titulo, children, className = '', acciones }) {
  return (
    <section className={`tarjeta ${className}`}>
      {(titulo || acciones) && <div className="tarjeta-cab"><h2>{titulo}</h2>{acciones}</div>}
      {children}
    </section>
  )
}

export function Boton({ variante = 'primario', className = '', ...props }) {
  return <button type="button" className={`btn btn-${variante} ${className}`} {...props} />
}

const COLORES_ESTADO = {
  CONFIRMADA: 'info', FACTURADA: 'ok', CANCELADA: 'neutro', BORRADOR: 'neutro', APROBADA: 'info',
  RECIBIDA_PARCIAL: 'alerta', RECIBIDA: 'ok', PENDIENTE: 'alerta', PAGADA: 'ok', RECHAZADA: 'peligro',
  ORDENADA: 'ok', VIGENTE: 'ok', LISTO: 'ok', ERROR: 'peligro', ENVIADO: 'ok', FALLIDO: 'peligro',
}
export function Estado({ valor }) {
  if (!valor) return null
  return <span className={`insignia insignia-${COLORES_ESTADO[valor] || 'neutro'}`}>{valor.replace('_', ' ').toLowerCase()}</span>
}

export function Vacio({ children = 'Sin resultados' }) {
  return <div className="vacio">{children}</div>
}

export function ErrorCaja({ error }) {
  if (!error) return null
  return (
    <div className="error-caja" role="alert">
      <strong>{error.message}</strong>
      {error.errores?.length > 0 && (
        <ul>{error.errores.filter((e) => e.campo).map((e, i) => <li key={i}><code>{e.campo}</code>: {e.mensaje}</li>)}</ul>
      )}
    </div>
  )
}

// ---------------------------------------------------------------- formularios
export function Campo({ etiqueta, error, children, ayuda, className = '' }) {
  const id = useId()
  const hijo = typeof children === 'function' ? children(id) : children
  return (
    <div className={`campo ${error ? 'con-error' : ''} ${className}`}>
      <label htmlFor={id}>{etiqueta}</label>
      {hijo}
      {ayuda && !error && <small className="tenue">{ayuda}</small>}
      {error && <small className="msg-error" role="alert">{error}</small>}
    </div>
  )
}

// Campo de contraseña con botón para mostrar u ocultar lo que se escribe
export function CampoClave({ id, value, onChange, autoComplete = 'current-password', autoFocus }) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="campo-clave">
      <input id={id} type={visible ? 'text' : 'password'} value={value} onChange={onChange}
             autoComplete={autoComplete} autoFocus={autoFocus} />
      <button type="button" className="btn-ver-clave" onClick={() => setVisible(!visible)}
              aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'} aria-pressed={visible}
              title={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}>
        {visible ? (
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" d="M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.1A9.8 9.8 0 0 1 12 5c5 0 9 4.5 10 7a12.6 12.6 0 0 1-3.2 4.3M6.6 6.6C4.4 8 2.8 10.1 2 12c1 2.5 5 7 10 7a9.6 9.6 0 0 0 5.4-1.6" /></svg>
        ) : (
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="none" stroke="currentColor" strokeWidth="2" d="M2 12c1-2.5 5-7 10-7s9 4.5 10 7c-1 2.5-5 7-10 7S3 14.5 2 12z" /><circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" strokeWidth="2" /></svg>
        )}
      </button>
    </div>
  )
}

// Campo controlado genérico según "tipo": text, number, date, select, textarea, checkbox, password
export function Entrada({ def, valor, onChange, error }) {
  const { nombre, etiqueta, tipo = 'text', opciones = [], requerido, ayuda, paso } = def
  return (
    <Campo etiqueta={etiqueta + (requerido ? ' *' : '')} error={error} ayuda={ayuda} className={def.ancho ? 'ancho' : ''}>
      {(id) => {
        if (tipo === 'select')
          return (
            <select id={id} value={valor ?? ''} onChange={(e) => onChange(nombre, e.target.value === '' ? null : e.target.value)}>
              <option value="">— Seleccione —</option>
              {opciones.map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
            </select>
          )
        if (tipo === 'textarea')
          return <textarea id={id} value={valor ?? ''} onChange={(e) => onChange(nombre, e.target.value)} rows={3} />
        if (tipo === 'password')
          return <CampoClave id={id} value={valor ?? ''} autoComplete="new-password" onChange={(e) => onChange(nombre, e.target.value)} />
        if (tipo === 'checkbox')
          return <input id={id} type="checkbox" checked={!!valor} onChange={(e) => onChange(nombre, e.target.checked)} />
        return (
          <input id={id} type={tipo} step={paso || (tipo === 'number' ? 'any' : undefined)} value={valor ?? ''}
                 onChange={(e) => onChange(nombre, e.target.value)} />
        )
      }}
    </Campo>
  )
}

export function Modal({ titulo, abierto, onCerrar, children, ancho }) {
  const ref = useRef(null)
  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (abierto && !d.open) d.showModal()
    if (!abierto && d.open) d.close()
  }, [abierto])
  return (
    <dialog ref={ref} className={`modal ${ancho ? 'modal-ancho' : ''}`} onClose={onCerrar} aria-label={titulo}>
      {abierto && (
        <>
          <div className="modal-cab">
            <h2>{titulo}</h2>
            <button type="button" className="btn btn-icono" onClick={onCerrar} aria-label="Cerrar">✕</button>
          </div>
          <div className="modal-cuerpo">{children}</div>
        </>
      )}
    </dialog>
  )
}

// ---------------------------------------------------------------- listados (usa la Búsqueda avanzada)
export function useListado(ruta, { orden, filtrosFijos = [], filtros = [], tamano = 20, extra = {} } = {}) {
  const [estado, setEstado] = useState({ pagina: 1, q: '', filtros, orden })
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState(null)
  const [cargando, setCargando] = useState(false)
  const [version, setVersion] = useState(0)
  const clave = JSON.stringify([ruta, estado, filtrosFijos, extra, version])

  useEffect(() => {
    if (!ruta) return
    let vigente = true
    setCargando(true)
    api(ruta, {
      params: { pagina: estado.pagina, tamano, q: estado.q, orden: estado.orden,
                f: [...filtrosFijos, ...estado.filtros], ...extra },
    })
      .then((d) => { if (vigente) { setDatos(d); setError(null) } })
      .catch((e) => vigente && setError(e))
      .finally(() => vigente && setCargando(false))
    return () => { vigente = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave])

  return {
    datos, error, cargando,
    recargar: () => setVersion((v) => v + 1),
    buscar: (q) => setEstado((e) => ({ ...e, q, pagina: 1 })),
    filtrar: (filtros) => setEstado((e) => ({ ...e, filtros, pagina: 1 })),
    ordenar: (campo) => setEstado((e) => ({ ...e, orden: e.orden === campo ? '-' + campo : campo })),
    irA: (pagina) => setEstado((e) => ({ ...e, pagina })),
    estado,
  }
}

export function Buscador({ onBuscar, placeholder = 'Buscar…' }) {
  const [texto, setTexto] = useState('')
  useEffect(() => {
    const t = setTimeout(() => onBuscar(texto), 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [texto])
  return (
    <input type="search" className="buscador" placeholder={placeholder} value={texto}
           aria-label={placeholder} onChange={(e) => setTexto(e.target.value)} />
  )
}

// columnas: [{ clave, titulo, render?, orden?: 'campo', alinear?: 'der' }]
export function Tabla({ columnas, filas, listado, onFila, vacio }) {
  if (!filas) return <div className="cargando">Cargando…</div>
  if (!filas.length) return <Vacio>{vacio}</Vacio>
  const orden = listado?.estado.orden || ''
  return (
    <div className="tabla-cont">
      <table className="tabla">
        <thead>
          <tr>
            {columnas.map((c) => (
              <th key={c.clave} className={c.alinear === 'der' ? 'der' : ''}
                  aria-sort={c.orden && orden.replace('-', '') === c.orden ? (orden.startsWith('-') ? 'descending' : 'ascending') : undefined}>
                {c.orden && listado ? (
                  <button type="button" className="th-orden" onClick={() => listado.ordenar(c.orden)}>
                    {c.titulo}{orden === c.orden ? ' ▲' : orden === '-' + c.orden ? ' ▼' : ''}
                  </button>
                ) : c.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((f, i) => (
            <tr key={f.id ?? i} onClick={onFila ? () => onFila(f) : undefined} className={onFila ? 'clic' : ''}
                tabIndex={onFila ? 0 : undefined} onKeyDown={onFila ? (e) => e.key === 'Enter' && onFila(f) : undefined}>
              {columnas.map((c) => (
                <td key={c.clave} className={c.alinear === 'der' ? 'der num' : ''}>{c.render ? c.render(f) : f[c.clave] ?? '—'}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Paginador({ listado }) {
  const d = listado.datos
  if (!d || d.total_paginas <= 1) return d ? <div className="paginador tenue">{d.total_elementos} registros</div> : null
  return (
    <nav className="paginador" aria-label="Paginación">
      <span className="tenue">{d.total_elementos} registros · página {d.pagina_actual} de {d.total_paginas}</span>
      <Boton variante="sec" disabled={d.pagina_actual <= 1} onClick={() => listado.irA(d.pagina_actual - 1)}>Anterior</Boton>
      <Boton variante="sec" disabled={d.pagina_actual >= d.total_paginas} onClick={() => listado.irA(d.pagina_actual + 1)}>Siguiente</Boton>
    </nav>
  )
}

// Hook para enviar formularios y mapear errores {campo: mensaje}
export function useEnvio() {
  const [errores, setErrores] = useState({})
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const enviar = async (fn) => {
    setEnviando(true); setErrores({}); setError(null)
    try { return await fn() } catch (e) {
      if (e instanceof ErrorApi) { setErrores(e.porCampo()); setError(e) } else setError(e)
      throw e
    } finally { setEnviando(false) }
  }
  return { errores, error, enviando, enviar, limpiar: () => { setErrores({}); setError(null) } }
}

// Opciones de un catálogo para <select>
export function useOpciones(ruta, texto, valor = 'id', params = {}) {
  const [opciones, setOpciones] = useState([])
  const clave = JSON.stringify([ruta, params])
  useEffect(() => {
    if (!ruta) return
    api(ruta, { params: { tamano: 100, ...params } })
      .then((d) => setOpciones((d.elementos || d).map((x) => ({ valor: x[valor], texto: typeof texto === 'function' ? texto(x) : x[texto], dato: x }))))
      .catch(() => setOpciones([]))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave])
  return opciones
}
