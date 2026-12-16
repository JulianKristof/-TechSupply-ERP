import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, onSesionExpirada } from './api'

const Contexto = createContext(null)

// Agrega el puesto del empleado vinculado al usuario (si lo tiene) para mostrarlo en la interfaz.
const conPuesto = (u) => api('/mi-expediente').then((e) => ({ ...u, puesto: e.puesto })).catch(() => u)

// Misma regla de comodines que el backend: "*", "ventas.*", "*.consultar".
export function permisoCoincide(otorgado, requerido) {
  if (otorgado === '*' || otorgado === requerido) return true
  const [om, oa] = otorgado.split('.')
  const [rm, ra] = requerido.split('.')
  return (om === '*' || om === rm) && (oa === '*' || oa === ra)
}

export function ProveedorSesion({ children }) {
  const [usuario, setUsuario] = useState(undefined) // undefined = cargando, null = sin sesión

  useEffect(() => {
    api('/auth/yo').then(conPuesto).then(setUsuario).catch(() => setUsuario(null))
    onSesionExpirada(() => setUsuario(null))
  }, [])

  // Renueva el token periódicamente mientras la pestaña está abierta.
  useEffect(() => {
    if (!usuario) return
    const t = setInterval(() => api('/auth/refrescar', { metodo: 'POST' }).catch(() => {}), 10 * 60 * 1000)
    return () => clearInterval(t)
  }, [usuario])

  const entrar = async (u, c) => {
    const r = await api('/auth/login', { metodo: 'POST', cuerpo: { usuario: u, contrasena: c } })
    setUsuario(await conPuesto(r.usuario))
  }
  const salir = async () => {
    await api('/auth/logout', { metodo: 'POST' }).catch(() => {})
    setUsuario(null)
  }
  const puede = useCallback(
    (...permisos) => !!usuario && permisos.some((p) => usuario.permisos.some((o) => permisoCoincide(o, p))),
    [usuario],
  )
  return <Contexto.Provider value={{ usuario, entrar, salir, puede }}>{children}</Contexto.Provider>
}

export const useSesion = () => useContext(Contexto)
