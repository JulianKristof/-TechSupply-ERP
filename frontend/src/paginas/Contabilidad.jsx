import { useMemo, useState } from 'react'
import { Boton, Buscador, Encabezado, Entrada, ErrorCaja, Estado, Modal, Paginador, Tabla, Tarjeta, useAvisos, useEnvio, useListado, useOpciones } from '../componentes/ui'
import { api, claveIdempotencia, dinero, fecha } from '../lib/api'
import { useSesion } from '../lib/sesion'

export function Polizas() {
  const { puede } = useSesion()
  const avisar = useAvisos()
  const listado = useListado('/polizas', { orden: '-id' })
  const cuentas = useOpciones('/cuentas-contables', (c) => `${c.codigo} — ${c.nombre}`, 'codigo')
  const [detalle, setDetalle] = useState(null)
  const [nueva, setNueva] = useState(false)
  const [cab, setCab] = useState({ tipo: 'DIARIO' })
  const [movs, setMovs] = useState([{ cuenta: '', cargo: '', abono: '' }, { cuenta: '', cargo: '', abono: '' }])
  const envio = useEnvio()
  const cargos = movs.reduce((s, m) => s + (Number(m.cargo) || 0), 0)
  const abonos = movs.reduce((s, m) => s + (Number(m.abono) || 0), 0)

  const guardar = async (e) => {
    e.preventDefault()
    try {
      const p = await envio.enviar(() => api('/polizas', { metodo: 'POST', cuerpo: {
        tipo: cab.tipo, concepto: cab.concepto || '', fecha: cab.fecha || null,
        movimientos: movs.filter((m) => m.cuenta).map((m) => ({ cuenta: m.cuenta, cargo: m.cargo || '0', abono: m.abono || '0' })),
      } }))
      avisar(`Póliza ${p.folio} registrada`); setNueva(false); listado.recargar()
    } catch { /* mostrado */ }
  }
  return (
    <>
      <Encabezado titulo="Pólizas contables" descripcion="Las operaciones de compras, ventas, pagos, inventario y nómina generan su póliza automáticamente.">
        {puede('contabilidad.crear') && <Boton onClick={() => { envio.limpiar(); setNueva(true) }}>+ Póliza manual</Boton>}
      </Encabezado>
      <Tarjeta>
        <div className="barra">
          <Buscador onBuscar={listado.buscar} placeholder="Buscar folio o concepto…" />
          <select aria-label="Tipo" onChange={(e) => listado.filtrar(e.target.value ? [`tipo:eq:${e.target.value}`] : [])}>
            <option value="">Todos los tipos</option><option>DIARIO</option><option>INGRESO</option><option>EGRESO</option>
          </select>
        </div>
        <Tabla filas={listado.datos?.elementos} listado={listado} onFila={(f) => api(`/polizas/${f.id}`).then(setDetalle)} columnas={[
          { clave: 'folio', titulo: 'Folio', orden: 'id' }, { clave: 'fecha', titulo: 'Fecha', orden: 'fecha', render: (f) => fecha(f.fecha) },
          { clave: 'tipo', titulo: 'Tipo' }, { clave: 'concepto', titulo: 'Concepto' },
          { clave: 'total', titulo: 'Importe', alinear: 'der', orden: 'total', render: (f) => dinero(f.total) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
      <Modal titulo={`Póliza ${detalle?.folio}`} abierto={!!detalle} onCerrar={() => setDetalle(null)}>
        {detalle && <>
          <p>{detalle.concepto} · {fecha(detalle.fecha)}</p>
          <Tabla filas={detalle.movimientos} columnas={[
            { clave: 'cuenta', titulo: 'Cuenta' }, { clave: 'nombre', titulo: 'Nombre' },
            { clave: 'cargo', titulo: 'Cargo', alinear: 'der', render: (f) => (Number(f.cargo) ? dinero(f.cargo) : '') },
            { clave: 'abono', titulo: 'Abono', alinear: 'der', render: (f) => (Number(f.abono) ? dinero(f.abono) : '') },
          ]} />
        </>}
      </Modal>
      <Modal titulo="Póliza manual" abierto={nueva} onCerrar={() => setNueva(false)} ancho>
        <form className="formulario" onSubmit={guardar}>
          <div className="rejilla-form">
            <Entrada def={{ nombre: 'tipo', etiqueta: 'Tipo', tipo: 'select', opciones: ['DIARIO', 'INGRESO', 'EGRESO'].map((t) => ({ valor: t, texto: t })) }}
                     valor={cab.tipo} onChange={(n, v) => setCab({ ...cab, [n]: v })} />
            <Entrada def={{ nombre: 'fecha', etiqueta: 'Fecha', tipo: 'date' }} valor={cab.fecha} onChange={(n, v) => setCab({ ...cab, [n]: v })} />
            <Entrada def={{ nombre: 'concepto', etiqueta: 'Concepto', requerido: true, ancho: true }} valor={cab.concepto} onChange={(n, v) => setCab({ ...cab, [n]: v })} error={envio.errores.concepto} />
          </div>
          <table className="tabla lineas">
            <thead><tr><th>Cuenta</th><th className="der">Cargo</th><th className="der">Abono</th></tr></thead>
            <tbody>{movs.map((m, i) => (
              <tr key={i}>
                <td><select aria-label={`Cuenta ${i + 1}`} value={m.cuenta} onChange={(e) => setMovs(movs.map((x, j) => (j === i ? { ...x, cuenta: e.target.value } : x)))}>
                  <option value="">— Cuenta —</option>{cuentas.map((c) => <option key={c.valor} value={c.valor}>{c.texto}</option>)}</select></td>
                <td className="der"><input aria-label={`Cargo ${i + 1}`} className="corto" type="number" step="0.01" min="0" value={m.cargo} onChange={(e) => setMovs(movs.map((x, j) => (j === i ? { ...x, cargo: e.target.value } : x)))} /></td>
                <td className="der"><input aria-label={`Abono ${i + 1}`} className="corto" type="number" step="0.01" min="0" value={m.abono} onChange={(e) => setMovs(movs.map((x, j) => (j === i ? { ...x, abono: e.target.value } : x)))} /></td>
              </tr>))}
              <tr><td><Boton variante="texto" onClick={() => setMovs([...movs, { cuenta: '', cargo: '', abono: '' }])}>+ Movimiento</Boton></td>
                <td className="der num"><strong>{dinero(cargos)}</strong></td><td className="der num"><strong>{dinero(abonos)}</strong></td></tr>
            </tbody>
          </table>
          {Math.abs(cargos - abonos) > 0.001 && <p className="texto-alerta">La póliza no cuadra: diferencia {dinero(cargos - abonos)}</p>}
          <ErrorCaja error={envio.error} />
          <div className="pie-form"><span className="espacio" /><Boton variante="sec" onClick={() => setNueva(false)}>Cancelar</Boton><button className="btn btn-primario" disabled={envio.enviando}>Registrar</button></div>
        </form>
      </Modal>
    </>
  )
}

function Cartera({ tipo }) {
  const esCxP = tipo === 'PAGO'
  const { puede } = useSesion()
  const avisar = useAvisos()
  const listado = useListado(esCxP ? '/cuentas-por-pagar' : '/cuentas-por-cobrar', { orden: 'vencimiento', filtros: ['estado:eq:PENDIENTE'] })
  const [estado, setEstado] = useState('PENDIENTE')
  const [cuenta, setCuenta] = useState(null)
  const [v, setV] = useState({})
  const envio = useEnvio()
  const clave = useMemo(() => (cuenta ? claveIdempotencia() : null), [cuenta])

  const pagar = async (e) => {
    e.preventDefault()
    try {
      await envio.enviar(() => api('/pagos', { metodo: 'POST', idempotencia: clave, cuerpo: {
        tipo, cuenta_id: cuenta.id, monto: v.monto || null, metodo: v.metodo || 'TRANSFERENCIA', referencia: v.referencia || null } }))
      avisar(esCxP ? 'Pago registrado' : 'Cobro registrado'); setCuenta(null); listado.recargar()
    } catch { /* mostrado */ }
  }
  return (
    <>
      <Encabezado titulo={esCxP ? 'Cuentas por pagar' : 'Cuentas por cobrar'}
                  descripcion={esCxP ? 'Obligaciones con proveedores generadas al recibir mercancía.' : 'Saldos de clientes generados por los pedidos.'} />
      <Tarjeta>
        <div className="barra">
          <Buscador onBuscar={listado.buscar} placeholder="Buscar concepto…" />
          <select aria-label="Estado" value={estado} onChange={(e) => { setEstado(e.target.value); listado.filtrar(e.target.value ? [`estado:eq:${e.target.value}`] : []) }}>
            <option value="">Todas</option><option value="PENDIENTE">Pendientes</option><option value="PAGADA">Pagadas</option><option value="CANCELADA">Canceladas</option>
          </select>
        </div>
        <Tabla filas={listado.datos?.elementos} listado={listado} columnas={[
          { clave: 'tercero', titulo: esCxP ? 'Proveedor' : 'Cliente', render: (f) => f.proveedor || f.cliente },
          { clave: 'concepto', titulo: 'Concepto' },
          { clave: 'vencimiento', titulo: 'Vence', orden: 'vencimiento', render: (f) => <span className={f.vencida ? 'texto-alerta' : ''}>{f.vencida && '⚠ '}{fecha(f.vencimiento)}</span> },
          { clave: 'monto', titulo: 'Monto', alinear: 'der', render: (f) => dinero(f.monto) },
          { clave: 'saldo', titulo: 'Saldo', alinear: 'der', orden: 'saldo', render: (f) => dinero(f.saldo) },
          { clave: 'estado', titulo: 'Estado', render: (f) => <Estado valor={f.estado} /> },
          { clave: 'acc', titulo: '', render: (f) => f.estado === 'PENDIENTE' && puede('contabilidad.pagos') && (
            <Boton variante="sec" onClick={() => { envio.limpiar(); setV({ monto: f.saldo, metodo: 'TRANSFERENCIA' }); setCuenta(f) }}>{esCxP ? 'Pagar' : 'Cobrar'}</Boton>) },
        ]} />
        <Paginador listado={listado} />
      </Tarjeta>
      <Modal titulo={esCxP ? 'Registrar pago' : 'Registrar cobro'} abierto={!!cuenta} onCerrar={() => setCuenta(null)}>
        {cuenta && <form className="formulario" onSubmit={pagar}>
          <p>{cuenta.proveedor || cuenta.cliente} — {cuenta.concepto}<br /><span className="tenue">Saldo: {dinero(cuenta.saldo)}</span></p>
          <div className="rejilla-form">
            <Entrada def={{ nombre: 'monto', etiqueta: 'Monto', tipo: 'number', requerido: true }} valor={v.monto} onChange={(n, x) => setV({ ...v, [n]: x })} error={envio.errores.monto} />
            <Entrada def={{ nombre: 'metodo', etiqueta: 'Método', tipo: 'select', opciones: ['TRANSFERENCIA', 'EFECTIVO', 'CHEQUE', 'TARJETA'].map((m) => ({ valor: m, texto: m.toLowerCase() })) }}
                     valor={v.metodo} onChange={(n, x) => setV({ ...v, [n]: x })} />
            <Entrada def={{ nombre: 'referencia', etiqueta: 'Referencia', ancho: true }} valor={v.referencia} onChange={(n, x) => setV({ ...v, [n]: x })} />
          </div>
          {envio.error && !envio.errores.monto && <ErrorCaja error={envio.error} />}
          <div className="pie-form"><span className="espacio" /><Boton variante="sec" onClick={() => setCuenta(null)}>Cancelar</Boton><button className="btn btn-primario" disabled={envio.enviando}>Registrar</button></div>
        </form>}
      </Modal>
    </>
  )
}

export const CuentasPorPagar = () => <Cartera tipo="PAGO" />
export const CuentasPorCobrar = () => <Cartera tipo="COBRO" />

