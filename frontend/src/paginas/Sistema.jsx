import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Boton, Buscador, Encabezado, Modal, Paginador, Tabla, Tarjeta, useListado } from '../componentes/ui'
import { api, fechaHora } from '../lib/api'

const ACCIONES = ['CREAR', 'ACTUALIZAR', 'ELIMINAR', 'OPERACION', 'LOGIN', 'LOGIN_FALLIDO', 'LOGOUT', 'BLOQUEO']

function Diferencias({ antes, despues }) {
  const claves = [...new Set([...Object.keys(antes || {}), ...Object.keys(despues || {})])]
  const fmt = (v) => (v === null || v === undefined ? '—' : typeof v === 'object' ? JSON.stringify(v) : String(v))
  return (
    <table className="tabla">
      <thead><tr><th>Campo</th><th>Valor anterior</th><th>Valor nuevo</th></tr></thead>
      <tbody>{claves.map((k) => {
        const cambio = antes && despues && fmt(antes[k]) !== fmt(despues[k])
        return <tr key={k} className={cambio ? 'resaltado' : ''}><td><code>{k}</code></td><td>{antes ? fmt(antes[k]) : ''}</td><td>{despues ? fmt(despues[k]) : ''}</td></tr>
      })}</tbody>
    </table>
  )
}

export function Auditoria() {
  const listado = useListado('/auditoria', { orden: '-id' })
  const [accion, setAccion] = useState('')
  const [entidad, setEntidad] = useState('')
  const [ver, setVer] = useState(null)
  useEffect(() => {
    listado.filtrar([accion && `accion:eq:${accion}`, entidad && `entidad:eq:${entidad}`].filter(Boolean))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accion, entidad])
  return (
    <>
      <Encabezado titulo="Auditoría" descripcion="Bitácora de solo inserción: quién hizo cada cambio, cuándo, desde dónde y qué valores modificó (RF-11)." />
      <Tarjeta>
        <div className="barra">
          <Buscador onBuscar={listado.buscar} placeholder="Usuario, entidad o id…" />
          <select aria-label="Acción" value={accion} onChange={(e) => setAccion(e.target.value)}>
            <option value="">Todas las acciones</option>{ACCIONES.map((a) => <option key={a}>{a}</option>)}
          </select>
          <input aria-label="Entidad" placeholder="Entidad (p. ej. Producto)" value={entidad} onChange={(e) => setEntidad(e.target.value)} />
        </div>
        <Tabla filas={listado.datos?.elementos} listado={listado} onFila={setVer} columnas={[
          { clave: 'fecha', titulo: 'Fecha', orden: 'fecha', render: (f) => fechaHora(f.fecha) },
          { clave: 'usuario', titulo: 'Usuario', orden: 'usuario_nombre' }, { clave: 'ip', titulo: 'IP' },
          { clave: 'accion', titulo: 'Acción' }, { clave: 'entidad', titulo: 'Entidad', orden: 'entidad' }, { clave: 'id_entidad', titulo: 'Id' },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
      <Modal titulo={ver ? `${ver.accion} · ${ver.entidad} ${ver.id_entidad ?? ''}` : ''} abierto={!!ver} onCerrar={() => setVer(null)} ancho>
        {ver && <>
          <p className="tenue">{fechaHora(ver.fecha)} · {ver.usuario || 'sistema'} · {ver.ip || ''}</p>
          <Diferencias antes={ver.valor_anterior} despues={ver.valor_nuevo} />
        </>}
      </Modal>
    </>
  )
}

export function Notificaciones({ onCambio }) {
  const [lista, setLista] = useState(null)
  const cargar = () => api('/notificaciones').then(setLista)
  useEffect(() => { cargar() }, [])
  const leer = async (n) => { if (!n.leida) { await api(`/notificaciones/${n.id}/leida`, { metodo: 'POST' }); cargar(); onCambio?.() } }
  const todas = async () => { await api('/notificaciones/leidas', { metodo: 'POST' }); cargar(); onCambio?.() }
  return (
    <>
      <Encabezado titulo="Notificaciones"><Boton variante="sec" onClick={todas}>Marcar todas como leídas</Boton></Encabezado>
      <Tarjeta>
        {!lista ? <div className="cargando">Cargando…</div> : lista.length === 0 ? <p className="tenue">No tiene notificaciones.</p> : (
          <ul className="notificaciones">
            {lista.map((n) => (
              <li key={n.id} className={n.leida ? '' : 'no-leida'}>
                <div>
                  <strong>{n.titulo}</strong>
                  <p>{n.mensaje}</p>
                  <small className="tenue">{fechaHora(n.creada_en)}</small>
                </div>
                <div className="acciones-fila">
                  {n.enlace && <Link className="btn btn-sec" to={n.enlace} onClick={() => leer(n)}>Ver</Link>}
                  {!n.leida && <Boton variante="texto" onClick={() => leer(n)}>Marcar leída</Boton>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Tarjeta>
    </>
  )
}
