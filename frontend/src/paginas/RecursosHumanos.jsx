import { useEffect, useState } from 'react'
import { Boton, Encabezado, Entrada, ErrorCaja, Estado, Modal, Paginador, Tabla, Tarjeta, useAvisos, useEnvio, useListado, useOpciones } from '../componentes/ui'
import { api, dinero, fecha, hoyISO } from '../lib/api'
import { useSesion } from '../lib/sesion'

// Mi expediente: cualquier usuario vinculado a un empleado registra su asistencia y pide vacaciones.
function useMiExpediente() {
  const [yo, setYo] = useState(null)
  const cargar = () => api('/mi-expediente').then(setYo).catch(() => setYo(false))
  useEffect(() => { cargar() }, [])
  return [yo, cargar]
}

export function Asistencia() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const esRRHH = puede('rrhh.consultar')
  const [yo] = useMiExpediente()
  const empleados = useOpciones(esRRHH ? '/empleados' : null, (e) => `${e.numero} — ${e.nombre}`)
  const [empleado, setEmpleado] = useState('')
  const listado = useListado(esRRHH ? '/asistencias' : null, { orden: '-fecha' })
  const registrar = async (tipo) => {
    const id = esRRHH ? Number(empleado) : yo?.id
    if (!id) { avisar('Seleccione un empleado', 'error'); return }
    try { await api('/asistencias', { metodo: 'POST', cuerpo: { empleado_id: id, tipo } }); avisar(`${tipo === 'ENTRADA' ? 'Entrada' : 'Salida'} registrada`); listado.recargar() }
    catch (e) { avisar(e.message, 'error') }
  }
  return (
    <>
      <Encabezado titulo="Asistencia" descripcion="Registro de entradas y salidas (RF-14)." />
      <Tarjeta titulo="Registrar">
        <div className="barra">
          {esRRHH ? (
            <select aria-label="Empleado" value={empleado} onChange={(e) => setEmpleado(e.target.value)}>
              <option value="">— Empleado —</option>{empleados.map((e) => <option key={e.valor} value={e.valor}>{e.texto}</option>)}
            </select>
          ) : yo ? <span>{yo.numero} — {yo.nombre}</span> : <span className="tenue">Su usuario no está vinculado a un empleado.</span>}
          <Boton onClick={() => registrar('ENTRADA')}>Registrar entrada</Boton>
          <Boton variante="sec" onClick={() => registrar('SALIDA')}>Registrar salida</Boton>
        </div>
      </Tarjeta>
      {esRRHH && (
        <Tarjeta titulo="Historial">
          <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
            { clave: 'fecha', titulo: 'Fecha', orden: 'fecha', render: (f) => fecha(f.fecha) }, { clave: 'empleado', titulo: 'Empleado', orden: 'empleado' },
            { clave: 'hora_entrada', titulo: 'Entrada', render: (f) => f.hora_entrada?.slice(0, 5) || '—' },
            { clave: 'hora_salida', titulo: 'Salida', render: (f) => f.hora_salida?.slice(0, 5) || '—' },
          ]} />
          <Paginador listado={listado} />
        </Tarjeta>
      )}
    </>
  )
}

export function Vacaciones() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const esRRHH = puede('rrhh.consultar')
  const [yo, recargarYo] = useMiExpediente()
  const empleados = useOpciones(esRRHH ? '/empleados' : null, (e) => `${e.numero} — ${e.nombre}`)
  const listado = useListado(esRRHH ? '/vacaciones' : null, { orden: '-id' })
  const [abierto, setAbierto] = useState(false)
  const [v, setV] = useState({})
  const [saldo, setSaldo] = useState(null)
  const envio = useEnvio()
  const empleadoId = esRRHH ? v.empleado_id : yo?.id

  useEffect(() => {
    if (empleadoId) api(`/empleados/${empleadoId}/vacaciones/saldo`).then(setSaldo).catch(() => setSaldo(null))
  }, [empleadoId])

  const solicitar = async (e) => {
    e.preventDefault()
    try {
      await envio.enviar(() => api('/vacaciones', { metodo: 'POST', cuerpo: { empleado_id: Number(empleadoId) || null, fecha_inicio: v.fecha_inicio || null, fecha_fin: v.fecha_fin || null, comentario: v.comentario || null } }))
      avisar('Solicitud enviada a Recursos Humanos'); setAbierto(false); setV({}); listado.recargar(); recargarYo()
    } catch { /* mostrado */ }
  }
  const resolver = async (s, aprobar) => {
    try { await api(`/vacaciones/${s.id}/resolver`, { metodo: 'POST', cuerpo: { aprobar } }); avisar(aprobar ? 'Aprobada' : 'Rechazada'); listado.recargar() }
    catch (e) { avisar(e.message, 'error') }
  }
  const cv = (n, x) => setV((s) => ({ ...s, [n]: x }))
  return (
    <>
      <Encabezado titulo="Vacaciones" descripcion="Días según la Ley Federal del Trabajo (reforma 2023), contados en días hábiles.">
        {(esRRHH || yo) && <Boton onClick={() => { envio.limpiar(); setAbierto(true) }}>+ Solicitar vacaciones</Boton>}
      </Encabezado>
      {yo && yo.vacaciones && (
        <div className="kpis">
          <div className="kpi"><span>Antigüedad</span><strong>{yo.vacaciones.anios_servicio} años</strong></div>
          <div className="kpi"><span>Días por ley</span><strong>{yo.vacaciones.dias_derecho}</strong></div>
          <div className="kpi"><span>Disponibles</span><strong>{yo.vacaciones.dias_disponibles}</strong></div>
        </div>
      )}
      {esRRHH && (
        <Tarjeta>
          <div className="barra">
            <select aria-label="Estado" onChange={(e) => listado.filtrar(e.target.value ? [`estado:eq:${e.target.value}`] : [])}>
              <option value="">Todas</option><option value="PENDIENTE">Pendientes</option><option value="APROBADA">Aprobadas</option><option value="RECHAZADA">Rechazadas</option>
            </select>
          </div>
          <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
            { clave: 'empleado', titulo: 'Empleado', orden: 'empleado' },
            { clave: 'fecha_inicio', titulo: 'Inicio', orden: 'fecha_inicio', render: (f) => fecha(f.fecha_inicio) },
            { clave: 'fecha_fin', titulo: 'Fin', render: (f) => fecha(f.fecha_fin) }, { clave: 'dias', titulo: 'Días hábiles', alinear: 'der' },
            { clave: 'comentario', titulo: 'Comentario' }, { clave: 'estado', titulo: 'Estado', render: (f) => <Estado valor={f.estado} /> },
            { clave: 'acc', titulo: '', render: (f) => f.estado === 'PENDIENTE' && puede('rrhh.aprobar') && (
              <span className="acciones-fila"><Boton variante="sec" onClick={() => resolver(f, true)}>Aprobar</Boton><Boton variante="texto" onClick={() => resolver(f, false)}>Rechazar</Boton></span>) },
          ]} />
          <Paginador listado={listado} />
        </Tarjeta>
      )}
      <Modal titulo="Solicitar vacaciones" abierto={abierto} onCerrar={() => setAbierto(false)}>
        <form className="formulario" onSubmit={solicitar}>
          <div className="rejilla-form">
            {esRRHH && <Entrada def={{ nombre: 'empleado_id', etiqueta: 'Empleado', tipo: 'select', opciones: empleados, requerido: true, ancho: true }} valor={v.empleado_id} onChange={cv} error={envio.errores.empleado_id} />}
            <Entrada def={{ nombre: 'fecha_inicio', etiqueta: 'Desde', tipo: 'date', requerido: true }} valor={v.fecha_inicio} onChange={cv} error={envio.errores.fecha_inicio} />
            <Entrada def={{ nombre: 'fecha_fin', etiqueta: 'Hasta', tipo: 'date', requerido: true }} valor={v.fecha_fin} onChange={cv} error={envio.errores.fecha_fin} />
            <Entrada def={{ nombre: 'comentario', etiqueta: 'Comentario', ancho: true }} valor={v.comentario} onChange={cv} />
          </div>
          {saldo && <p className="tenue">Disponibles: <strong>{saldo.dias_disponibles}</strong> de {saldo.dias_derecho} días ({saldo.anios_servicio} años de servicio).</p>}
          {envio.error && !envio.errores.fecha_inicio && !envio.errores.fecha_fin && <ErrorCaja error={envio.error} />}
          <div className="pie-form"><span className="espacio" /><Boton variante="sec" onClick={() => setAbierto(false)}>Cancelar</Boton><button className="btn btn-primario" disabled={envio.enviando}>Enviar</button></div>
        </form>
      </Modal>
    </>
  )
}

export function Nominas() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const listado = useListado('/nominas')
  const [detalle, setDetalle] = useState(null)
  const [abierto, setAbierto] = useState(false)
  const [v, setV] = useState({ fecha_pago: hoyISO(), descontar_faltas: false })
  const envio = useEnvio()
  const generar = async (e) => {
    e.preventDefault()
    try {
      const n = await envio.enviar(() => api('/nominas', { metodo: 'POST', cuerpo: { periodo_inicio: v.periodo_inicio || null, periodo_fin: v.periodo_fin || null, fecha_pago: v.fecha_pago || null, descontar_faltas: !!v.descontar_faltas } }))
      avisar(`Nómina ${n.folio} generada por ${dinero(n.total)}`); setAbierto(false); setDetalle(n); listado.recargar()
    } catch { /* mostrado */ }
  }
  const cv = (n, x) => setV((s) => ({ ...s, [n]: x }))
  return (
    <>
      <Encabezado titulo="Nómina" descripcion="Nómina simplificada integrada con Contabilidad (sin ISR ni IMSS en el prototipo).">
        {puede('rrhh.nomina') && <Boton onClick={() => { envio.limpiar(); setAbierto(true) }}>+ Generar nómina</Boton>}
      </Encabezado>
      <Tarjeta>
        <Tabla filas={listado.datos?.elementos} listado={listado} onFila={(f) => api(`/nominas/${f.id}`).then(setDetalle)} columnas={[
          { clave: 'folio', titulo: 'Folio' }, { clave: 'periodo', titulo: 'Periodo', render: (f) => `${fecha(f.periodo_inicio)} – ${fecha(f.periodo_fin)}` },
          { clave: 'fecha_pago', titulo: 'Pago', render: (f) => fecha(f.fecha_pago) }, { clave: 'empleados', titulo: 'Empleados', alinear: 'der' },
          { clave: 'total', titulo: 'Total', alinear: 'der', render: (f) => dinero(f.total) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
      <Modal titulo={`Nómina ${detalle?.folio}`} abierto={!!detalle} onCerrar={() => setDetalle(null)} ancho>
        {detalle && <Tabla filas={detalle.detalles} columnas={[
          { clave: 'numero', titulo: 'Núm.' }, { clave: 'empleado', titulo: 'Empleado' }, { clave: 'dias_pagados', titulo: 'Días', alinear: 'der' },
          { clave: 'faltas', titulo: 'Faltas', alinear: 'der' }, { clave: 'percepciones', titulo: 'Percepciones', alinear: 'der', render: (f) => dinero(f.percepciones) },
          { clave: 'deducciones', titulo: 'Deducciones', alinear: 'der', render: (f) => dinero(f.deducciones) },
          { clave: 'neto', titulo: 'Neto', alinear: 'der', render: (f) => dinero(f.neto) },
        ]} />}
      </Modal>
      <Modal titulo="Generar nómina" abierto={abierto} onCerrar={() => setAbierto(false)}>
        <form className="formulario" onSubmit={generar}>
          <div className="rejilla-form">
            <Entrada def={{ nombre: 'periodo_inicio', etiqueta: 'Periodo desde', tipo: 'date', requerido: true }} valor={v.periodo_inicio} onChange={cv} error={envio.errores.periodo_inicio || envio.errores.inicio} />
            <Entrada def={{ nombre: 'periodo_fin', etiqueta: 'Periodo hasta', tipo: 'date', requerido: true }} valor={v.periodo_fin} onChange={cv} error={envio.errores.periodo_fin || envio.errores.fin} />
            <Entrada def={{ nombre: 'fecha_pago', etiqueta: 'Fecha de pago', tipo: 'date', requerido: true }} valor={v.fecha_pago} onChange={cv} />
            <Entrada def={{ nombre: 'descontar_faltas', etiqueta: 'Descontar faltas según asistencia', tipo: 'checkbox' }} valor={v.descontar_faltas} onChange={cv} />
          </div>
          <ErrorCaja error={envio.error} />
          <div className="pie-form"><span className="espacio" /><Boton variante="sec" onClick={() => setAbierto(false)}>Cancelar</Boton><button className="btn btn-primario" disabled={envio.enviando}>Generar</button></div>
        </form>
      </Modal>
    </>
  )
}
