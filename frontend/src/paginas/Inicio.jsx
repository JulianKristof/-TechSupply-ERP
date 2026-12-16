import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Encabezado, ErrorCaja, Tabla, Tarjeta, useOpciones } from '../componentes/ui'
import { api, dinero, fecha, hoyISO, numero } from '../lib/api'
import { useSesion } from '../lib/sesion'

// Gráfica de columnas de una sola serie: marcas delgadas, extremo redondeado de 4 px,
// eje y cuadrícula discretos, tooltip al pasar el cursor o enfocar con el teclado.
function Columnas({ datos, etiqueta, valor, formato, alto = 220 }) {
  const [activo, setActivo] = useState(null)
  if (!datos.length) return <p className="tenue">Sin datos en el periodo.</p>
  const ancho = 720, izq = 64, abajo = 28, arriba = 12
  const max = Math.max(...datos.map((d) => Number(d[valor]))) || 1
  const paso = Math.pow(10, Math.floor(Math.log10(max)))
  const tope = Math.ceil(max / paso) * paso
  const marcas = [0, tope / 2, tope]
  const banda = (ancho - izq) / datos.length
  const barra = Math.max(Math.min(banda - 2, 18), 2)
  const y = (v) => arriba + (alto - arriba - abajo) * (1 - v / tope)
  return (
    <div className="grafica" onMouseLeave={() => setActivo(null)}>
      <svg viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label="Gráfica de columnas; los valores están en la tabla">
        {marcas.map((m) => (
          <g key={m}>
            <line x1={izq} x2={ancho} y1={y(m)} y2={y(m)} className="cuadricula" />
            <text x={izq - 8} y={y(m) + 4} textAnchor="end" className="eje">{formato(m, true)}</text>
          </g>
        ))}
        {datos.map((d, i) => {
          const v = Number(d[valor]), x = izq + i * banda + (banda - barra) / 2, h = Math.max(alto - abajo - y(v), 1)
          const r = Math.min(4, h, barra / 2)
          return (
            <g key={i} tabIndex={0} onMouseEnter={() => setActivo(i)} onFocus={() => setActivo(i)} onBlur={() => setActivo(null)}>
              <rect x={izq + i * banda} y={arriba} width={banda} height={alto - arriba - abajo} fill="transparent" />
              <path className={`serie ${activo === i ? 'activa' : ''}`}
                    d={`M${x},${alto - abajo} V${alto - abajo - h + r} Q${x},${alto - abajo - h} ${x + r},${alto - abajo - h} H${x + barra - r} Q${x + barra},${alto - abajo - h} ${x + barra},${alto - abajo - h + r} V${alto - abajo} Z`} />
              {(datos.length <= 12 || i % Math.ceil(datos.length / 8) === 0) && (
                <text x={x + barra / 2} y={alto - 10} textAnchor="middle" className="eje">{etiqueta(d, true)}</text>)}
            </g>
          )
        })}
        <line x1={izq} x2={ancho} y1={alto - abajo} y2={alto - abajo} className="base" />
      </svg>
      {activo !== null && (
        <div className="tooltip" style={{ left: `${((izq + (activo + 0.5) * banda) / ancho) * 100}%` }}>
          <span>{etiqueta(datos[activo])}</span><strong>{formato(datos[activo][valor])}</strong>
        </div>
      )}
    </div>
  )
}

function Barras({ datos, etiqueta, valor, formato }) {
  const max = Math.max(...datos.map((d) => Number(d[valor])), 1)
  return (
    <ul className="barras">
      {datos.map((d, i) => (
        <li key={i} title={`${etiqueta(d)}: ${formato(d[valor])}`}>
          <span className="barras-etq">{etiqueta(d)}</span>
          <span className="barras-pista"><span className="barras-valor" style={{ width: `${(Number(d[valor]) / max) * 100}%` }} /></span>
          <span className="num">{formato(d[valor])}</span>
        </li>
      ))}
    </ul>
  )
}

const compacto = (v, eje) => {
  const n = Number(v)
  if (eje && n >= 1000) return `$${numero(n / 1000)} k`
  return dinero(n)
}

const hace30Dias = () => new Date(Date.now() - 29 * 864e5).toLocaleDateString('en-CA')

function Panel() {
  const almacenes = useOpciones('/almacenes', (a) => a.sede)
  const [f, setF] = useState({ fecha_inicio: hace30Dias(), fecha_fin: hoyISO(), almacen_id: '' })
  const [p, setP] = useState(null)
  const [error, setError] = useState(null)
  const [verTabla, setVerTabla] = useState(false)
  useEffect(() => { api('/reportes/indicadores', { params: f }).then(setP).catch(setError) }, [f])
  if (error) return <ErrorCaja error={error} />
  return (
    <>
      <div className="barra filtros">
        <label>Desde <input type="date" value={f.fecha_inicio} onChange={(e) => setF({ ...f, fecha_inicio: e.target.value })} /></label>
        <label>Hasta <input type="date" value={f.fecha_fin} onChange={(e) => setF({ ...f, fecha_fin: e.target.value })} /></label>
        <select aria-label="Sede" value={f.almacen_id} onChange={(e) => setF({ ...f, almacen_id: e.target.value })}>
          <option value="">Todas las sedes</option>{almacenes.map((a) => <option key={a.valor} value={a.valor}>{a.texto}</option>)}
        </select>
      </div>
      {!p ? <div className="cargando">Cargando indicadores…</div> : <>
        <div className="kpis">
          <div className="kpi"><span>Ventas netas</span><strong>{dinero(p.ventas.ventas_netas)}</strong><small>{p.ventas.pedidos} pedidos · ticket {dinero(p.ventas.ticket_promedio)}</small></div>
          <div className="kpi"><span>Utilidad bruta</span><strong>{dinero(p.ventas.utilidad_bruta)}</strong><small>Margen {numero(p.ventas.margen_bruto)} %</small></div>
          <div className="kpi"><span>Compras</span><strong>{dinero(p.compras.compras)}</strong><small>{p.compras.ordenes} órdenes</small></div>
          <div className="kpi"><span>Valor del inventario</span><strong>{dinero(p.inventario.valor_inventario)}</strong>
            <small>{Number(p.inventario.bajo_minimo) > 0 ? <Link to="/inventario/existencias?bajo_minimo=1" className="texto-alerta">⚠ {p.inventario.bajo_minimo} bajo el mínimo</Link> : 'Sin alertas de stock'}</small></div>
          <div className="kpi"><span>Por cobrar</span><strong>{dinero(p.cartera.por_cobrar)}</strong><small>Vencido {dinero(p.cartera.por_cobrar_vencido)}</small></div>
          <div className="kpi"><span>Por pagar</span><strong>{dinero(p.cartera.por_pagar)}</strong><small>Próximos 7 días {dinero(p.cartera.por_pagar_7_dias)}</small></div>
        </div>
        <Tarjeta titulo="Ventas netas por día" acciones={<button type="button" className="btn btn-texto" onClick={() => setVerTabla(!verTabla)}>{verTabla ? 'Ver gráfica' : 'Ver tabla'}</button>}>
          {verTabla
            ? <Tabla filas={p.serie_ventas} columnas={[{ clave: 'fecha', titulo: 'Fecha', render: (r) => fecha(r.fecha) },
                { clave: 'ventas', titulo: 'Ventas netas', alinear: 'der', render: (r) => dinero(r.ventas) },
                { clave: 'utilidad', titulo: 'Utilidad bruta', alinear: 'der', render: (r) => dinero(r.utilidad) }]} />
            : <Columnas datos={p.serie_ventas} valor="ventas" formato={compacto}
                        etiqueta={(d, corto) => (corto ? d.fecha.slice(8, 10) + '/' + d.fecha.slice(5, 7) : fecha(d.fecha))} />}
        </Tarjeta>
        <div className="dos-columnas">
          <Tarjeta titulo="Productos más vendidos"><Barras datos={p.top_productos} valor="importe" formato={dinero} etiqueta={(d) => d.nombre} /></Tarjeta>
          <Tarjeta titulo="Ventas netas por sede"><Barras datos={p.ventas_por_sede} valor="ventas" formato={dinero} etiqueta={(d) => d.sede} /></Tarjeta>
        </div>
      </>}
    </>
  )
}

const ATAJOS = [
  ['ventas.crear', '/ventas/pedidos/nuevo', 'Registrar un pedido'],
  ['inventario.consultar', '/inventario/existencias', 'Consultar existencias'],
  ['compras.recibir', '/compras/ordenes', 'Recibir mercancía'],
  ['compras.crear', '/compras/ordenes/nueva', 'Nueva orden de compra'],
  ['contabilidad.pagos', '/contabilidad/cxp', 'Cuentas por pagar'],
  ['rrhh.consultar', '/rrhh/vacaciones', 'Solicitudes de vacaciones'],
  ['reportes.consultar', '/reportes', 'Reportes'],
]

export default function Inicio() {
  const { usuario, puede } = useSesion()
  return (
    <>
      <Encabezado titulo={`Hola, ${usuario.nombre.split(' ')[0]}`}
                  descripcion={usuario.puesto ? `${usuario.puesto} · rol ${usuario.rol}` : `Rol: ${usuario.rol}`} />
      {puede('reportes.dashboard') ? <Panel /> : (
        <div className="atajos">
          {ATAJOS.filter(([p]) => puede(p)).map(([, ruta, texto]) => <Link key={ruta} to={ruta} className="atajo">{texto} →</Link>)}
          <Link to="/rrhh/asistencia" className="atajo">Registrar mi asistencia →</Link>
        </div>
      )}
    </>
  )
}
