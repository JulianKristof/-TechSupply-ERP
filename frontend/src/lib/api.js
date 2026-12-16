// Cliente HTTP de la API. La sesión viaja en una cookie HttpOnly (el token nunca se
// guarda en localStorage); las operaciones que modifican datos envían el token CSRF.

export class ErrorApi extends Error {
  constructor(status, cuerpo) {
    super(cuerpo?.detalle || `Error ${status}`)
    this.status = status
    this.errores = cuerpo?.errores || []
  }
  // { campo: mensaje } para mostrar cada error junto a su campo
  porCampo() {
    return Object.fromEntries(this.errores.map((e) => [e.campo, e.mensaje]))
  }
}

const leerCookie = (nombre) =>
  document.cookie.split('; ').find((c) => c.startsWith(nombre + '='))?.split('=')[1]

let alExpirar = () => {}
export const onSesionExpirada = (fn) => { alExpirar = fn }

export function claveIdempotencia() {
  return crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

export async function api(ruta, { metodo = 'GET', cuerpo, params, idempotencia, crudo = false } = {}) {
  const url = new URL('/api' + ruta, window.location.origin)
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v === undefined || v === null || v === '') continue
      if (Array.isArray(v)) v.forEach((x) => url.searchParams.append(k, x))
      else url.searchParams.set(k, v)
    }
  }
  const cabeceras = {}
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json'
  if (metodo !== 'GET') cabeceras['X-CSRF-Token'] = decodeURIComponent(leerCookie('erp_csrf') || '')
  if (idempotencia) cabeceras['Idempotency-Key'] = idempotencia
  const r = await fetch(url, {
    method: metodo, headers: cabeceras, credentials: 'same-origin',
    body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
  })
  if (r.status === 401 && !ruta.startsWith('/auth/login')) alExpirar()
  if (crudo && r.ok) return r
  if (r.status === 204) return null
  const tipo = r.headers.get('content-type') || ''
  const datos = tipo.includes('json') ? await r.json() : await r.text()
  if (!r.ok) throw new ErrorApi(r.status, typeof datos === 'object' ? datos : { detalle: datos })
  return datos
}

export async function descargar(ruta, params) {
  const r = await api(ruta, { params, crudo: true })
  if (r.status === 202) return r.json()
  const disp = r.headers.get('content-disposition') || ''
  const nombre = /filename="?([^"]+)"?/.exec(disp)?.[1] || 'reporte'
  const blob = await r.blob()
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = nombre
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  return null
}

// ---------------------------------------------------------------- formato
const mx = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const num = new Intl.NumberFormat('es-MX', { maximumFractionDigits: 3 })
export const dinero = (v) => (v === null || v === undefined || v === '' ? '—' : mx.format(Number(v)))
export const numero = (v) => (v === null || v === undefined || v === '' ? '—' : num.format(Number(v)))
export const fecha = (v) => {
  if (!v) return '—'
  const d = new Date(v.length === 10 ? v + 'T12:00:00' : v)
  return d.toLocaleDateString('es-MX', { day: '2-digit', month: 'short', year: 'numeric' })
}
export const fechaHora = (v) =>
  v ? new Date(v).toLocaleString('es-MX', { dateStyle: 'short', timeStyle: 'short' }) : '—'
export const hoyISO = () => new Date().toLocaleDateString('en-CA')
export const primerDiaMesISO = () => hoyISO().slice(0, 8) + '01'
