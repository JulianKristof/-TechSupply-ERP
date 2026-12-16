// Pantalla genérica de catálogo: listar, buscar, crear, editar y dar de baja.
// Cada catálogo (productos, proveedores, clientes, empleados…) solo declara columnas y campos.
import { useState } from 'react'
import { api } from '../lib/api'
import { useSesion } from '../lib/sesion'
import { Boton, Buscador, Encabezado, Entrada, ErrorCaja, Modal, Paginador, Tabla, Tarjeta, useAvisos, useEnvio, useListado } from './ui'

function normalizar(campos, valores) {
  const salida = {}
  for (const c of campos) {
    let v = valores[c.nombre]
    if (c.tipo === 'checkbox') { salida[c.nombre] = !!v; continue }
    if (v === '' || v === undefined) v = null
    if (v !== null && c.tipo === 'select' && c.entero) v = Number(v)
    if (v !== null && c.tipo === 'number' && c.entero) v = Number(v)
    salida[c.nombre] = v
  }
  return salida
}

export default function Catalogo({ titulo, descripcion, ruta, permiso, columnas, campos, orden, valoresIniciales = {}, extraAcciones }) {
  const { puede } = useSesion()
  const listado = useListado(ruta, { orden })
  const avisar = useAvisos()
  const [editando, setEditando] = useState(null) // null | {} (nuevo) | registro
  const [valores, setValores] = useState({})
  const envio = useEnvio()

  const abrir = (registro) => {
    envio.limpiar()
    setEditando(registro || {})
    const v = { ...valoresIniciales }
    for (const c of campos) if (registro && registro[c.nombre] !== undefined) v[c.nombre] = registro[c.nombre]
    setValores(v)
  }
  const cambiar = (n, v) => setValores((x) => ({ ...x, [n]: v }))

  const guardar = async (e) => {
    e.preventDefault()
    const cuerpo = normalizar(campos, valores)
    try {
      await envio.enviar(() =>
        editando.id
          ? api(`${ruta}/${editando.id}`, { metodo: 'PUT', cuerpo: { ...cuerpo, version: editando.version } })
          : api(ruta, { metodo: 'POST', cuerpo }))
      avisar(editando.id ? 'Cambios guardados' : 'Registro creado')
      setEditando(null)
      listado.recargar()
    } catch { /* errores mostrados en el formulario */ }
  }

  const darDeBaja = async () => {
    if (!window.confirm('¿Dar de baja este registro? Se conserva en el historial.')) return
    try {
      await envio.enviar(() => api(`${ruta}/${editando.id}`, { metodo: 'DELETE' }))
      avisar('Registro dado de baja')
      setEditando(null)
      listado.recargar()
    } catch { /* mostrado */ }
  }

  const puedeEditar = editando?.id ? puede(`${permiso}.editar`) : puede(`${permiso}.crear`)

  return (
    <>
      <Encabezado titulo={titulo} descripcion={descripcion}>
        {extraAcciones}
        {puede(`${permiso}.crear`) && <Boton onClick={() => abrir(null)}>+ Nuevo</Boton>}
      </Encabezado>
      <Tarjeta>
        <div className="barra"><Buscador onBuscar={listado.buscar} /></div>
        <ErrorCaja error={listado.error} />
        <Tabla columnas={columnas} filas={listado.datos?.elementos} listado={listado} onFila={abrir} />
        <Paginador listado={listado} />
      </Tarjeta>

      <Modal titulo={editando?.id ? `Editar ${titulo.toLowerCase()}` : `Nuevo registro — ${titulo}`}
             abierto={!!editando} onCerrar={() => setEditando(null)}>
        <form onSubmit={guardar} className="formulario">
          <fieldset disabled={!puedeEditar}>
            <div className="rejilla-form">
              {campos.map((c) => (
                <Entrada key={c.nombre} def={c} valor={valores[c.nombre]} onChange={cambiar} error={envio.errores[c.nombre]} />
              ))}
            </div>
          </fieldset>
          {envio.error && !Object.keys(envio.errores).some((k) => campos.some((c) => c.nombre === k)) && <ErrorCaja error={envio.error} />}
          <div className="pie-form">
            {editando?.id && puede(`${permiso}.eliminar`) && (
              <Boton variante="peligro" onClick={darDeBaja} disabled={envio.enviando}>Dar de baja</Boton>
            )}
            <span className="espacio" />
            <Boton variante="sec" onClick={() => setEditando(null)}>Cerrar</Boton>
            {puedeEditar && <button className="btn btn-primario" type="submit" disabled={envio.enviando}>Guardar</button>}
          </div>
        </form>
      </Modal>
    </>
  )
}
