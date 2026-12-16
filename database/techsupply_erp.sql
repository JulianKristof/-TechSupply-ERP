--
-- PostgreSQL database dump
--

\restrict icY2cWjhZghbnXpLppX4rPX6yP7JPavPIJFVoJLhixfg13vHt65srPIXwWQE5LC

-- Dumped from database version 18.7
-- Dumped by pg_dump version 19.0

-- Started on 2026-12-16 00:35:44

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 289 (class 1255 OID 16900)
-- Name: auditoria_solo_insercion(); Type: FUNCTION; Schema: public; Owner: techsupply
--

CREATE FUNCTION public.auditoria_solo_insercion() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            RAISE EXCEPTION 'La bitácora de auditoría no se puede modificar ni borrar';
        END; $$;


ALTER FUNCTION public.auditoria_solo_insercion() OWNER TO techsupply;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 228 (class 1259 OID 16951)
-- Name: almacen; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.almacen (
    codigo character varying(20) NOT NULL,
    nombre character varying(100) NOT NULL,
    sede character varying(100) NOT NULL,
    direccion character varying(200),
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.almacen OWNER TO techsupply;

--
-- TOC entry 227 (class 1259 OID 16950)
-- Name: almacen_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.almacen_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.almacen_id_seq OWNER TO techsupply;

--
-- TOC entry 5518 (class 0 OID 0)
-- Dependencies: 227
-- Name: almacen_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.almacen_id_seq OWNED BY public.almacen.id;


--
-- TOC entry 246 (class 1259 OID 17195)
-- Name: archivo_reporte; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.archivo_reporte (
    id integer NOT NULL,
    reporte_id character varying(60) NOT NULL,
    usuario_id integer,
    formato character varying(5) NOT NULL,
    parametros jsonb NOT NULL,
    estado character varying(12) NOT NULL,
    nombre_archivo character varying(200),
    ruta character varying(300),
    error text,
    creado_en timestamp with time zone DEFAULT now() NOT NULL,
    terminado_en timestamp with time zone
);


ALTER TABLE public.archivo_reporte OWNER TO techsupply;

--
-- TOC entry 245 (class 1259 OID 17194)
-- Name: archivo_reporte_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.archivo_reporte_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.archivo_reporte_id_seq OWNER TO techsupply;

--
-- TOC entry 5519 (class 0 OID 0)
-- Dependencies: 245
-- Name: archivo_reporte_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.archivo_reporte_id_seq OWNED BY public.archivo_reporte.id;


--
-- TOC entry 276 (class 1259 OID 17673)
-- Name: asistencia; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.asistencia (
    id integer NOT NULL,
    empleado_id integer NOT NULL,
    fecha date NOT NULL,
    hora_entrada time without time zone,
    hora_salida time without time zone,
    observaciones character varying(200)
);


ALTER TABLE public.asistencia OWNER TO techsupply;

--
-- TOC entry 275 (class 1259 OID 17672)
-- Name: asistencia_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.asistencia_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.asistencia_id_seq OWNER TO techsupply;

--
-- TOC entry 5520 (class 0 OID 0)
-- Dependencies: 275
-- Name: asistencia_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.asistencia_id_seq OWNED BY public.asistencia.id;


--
-- TOC entry 232 (class 1259 OID 16996)
-- Name: cliente; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.cliente (
    rfc character varying(13) NOT NULL,
    nombre character varying(150) NOT NULL,
    correo character varying(120),
    telefono character varying(20),
    direccion character varying(200),
    limite_credito numeric(14,2) NOT NULL,
    dias_credito integer NOT NULL,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.cliente OWNER TO techsupply;

--
-- TOC entry 231 (class 1259 OID 16995)
-- Name: cliente_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.cliente_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cliente_id_seq OWNER TO techsupply;

--
-- TOC entry 5521 (class 0 OID 0)
-- Dependencies: 231
-- Name: cliente_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.cliente_id_seq OWNED BY public.cliente.id;


--
-- TOC entry 234 (class 1259 OID 17020)
-- Name: cuenta_contable; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.cuenta_contable (
    codigo character varying(20) NOT NULL,
    nombre character varying(120) NOT NULL,
    tipo character varying(10) NOT NULL,
    naturaleza character varying(10) NOT NULL,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.cuenta_contable OWNER TO techsupply;

--
-- TOC entry 233 (class 1259 OID 17019)
-- Name: cuenta_contable_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.cuenta_contable_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cuenta_contable_id_seq OWNER TO techsupply;

--
-- TOC entry 5522 (class 0 OID 0)
-- Dependencies: 233
-- Name: cuenta_contable_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.cuenta_contable_id_seq OWNED BY public.cuenta_contable.id;


--
-- TOC entry 274 (class 1259 OID 17643)
-- Name: cuenta_por_cobrar; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.cuenta_por_cobrar (
    id integer NOT NULL,
    cliente_id integer NOT NULL,
    orden_venta_id integer,
    concepto character varying(200) NOT NULL,
    monto numeric(14,2) NOT NULL,
    saldo numeric(14,2) NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    vencimiento date NOT NULL,
    estado character varying(12) NOT NULL,
    CONSTRAINT ck_cxc_saldo CHECK (((saldo >= (0)::numeric) AND (saldo <= monto)))
);


ALTER TABLE public.cuenta_por_cobrar OWNER TO techsupply;

--
-- TOC entry 273 (class 1259 OID 17642)
-- Name: cuenta_por_cobrar_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.cuenta_por_cobrar_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cuenta_por_cobrar_id_seq OWNER TO techsupply;

--
-- TOC entry 5523 (class 0 OID 0)
-- Dependencies: 273
-- Name: cuenta_por_cobrar_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.cuenta_por_cobrar_id_seq OWNED BY public.cuenta_por_cobrar.id;


--
-- TOC entry 284 (class 1259 OID 17773)
-- Name: cuenta_por_pagar; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.cuenta_por_pagar (
    id integer NOT NULL,
    proveedor_id integer NOT NULL,
    orden_compra_id integer,
    recepcion_id integer,
    concepto character varying(200) NOT NULL,
    monto numeric(14,2) NOT NULL,
    saldo numeric(14,2) NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    vencimiento date NOT NULL,
    estado character varying(12) NOT NULL,
    aviso_enviado boolean NOT NULL,
    CONSTRAINT ck_cxp_saldo CHECK (((saldo >= (0)::numeric) AND (saldo <= monto)))
);


ALTER TABLE public.cuenta_por_pagar OWNER TO techsupply;

--
-- TOC entry 283 (class 1259 OID 17772)
-- Name: cuenta_por_pagar_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.cuenta_por_pagar_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cuenta_por_pagar_id_seq OWNER TO techsupply;

--
-- TOC entry 5524 (class 0 OID 0)
-- Dependencies: 283
-- Name: cuenta_por_pagar_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.cuenta_por_pagar_id_seq OWNED BY public.cuenta_por_pagar.id;


--
-- TOC entry 286 (class 1259 OID 17809)
-- Name: detalle_nomina; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.detalle_nomina (
    id integer NOT NULL,
    nomina_id integer NOT NULL,
    empleado_id integer NOT NULL,
    dias_pagados integer NOT NULL,
    salario_diario numeric(14,2) NOT NULL,
    faltas integer NOT NULL,
    percepciones numeric(14,2) NOT NULL,
    deducciones numeric(14,2) NOT NULL,
    neto numeric(14,2) NOT NULL
);


ALTER TABLE public.detalle_nomina OWNER TO techsupply;

--
-- TOC entry 285 (class 1259 OID 17808)
-- Name: detalle_nomina_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.detalle_nomina_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.detalle_nomina_id_seq OWNER TO techsupply;

--
-- TOC entry 5525 (class 0 OID 0)
-- Dependencies: 285
-- Name: detalle_nomina_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.detalle_nomina_id_seq OWNED BY public.detalle_nomina.id;


--
-- TOC entry 262 (class 1259 OID 17457)
-- Name: detalle_oc; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.detalle_oc (
    id integer NOT NULL,
    orden_id integer NOT NULL,
    producto_id integer NOT NULL,
    cantidad numeric(14,3) NOT NULL,
    costo_unitario numeric(14,4) NOT NULL,
    cantidad_recibida numeric(14,3) NOT NULL,
    importe numeric(14,2) NOT NULL,
    CONSTRAINT ck_detalle_oc_cantidad CHECK ((cantidad > (0)::numeric)),
    CONSTRAINT ck_detalle_oc_recibida CHECK (((cantidad_recibida >= (0)::numeric) AND (cantidad_recibida <= cantidad)))
);


ALTER TABLE public.detalle_oc OWNER TO techsupply;

--
-- TOC entry 261 (class 1259 OID 17456)
-- Name: detalle_oc_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.detalle_oc_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.detalle_oc_id_seq OWNER TO techsupply;

--
-- TOC entry 5526 (class 0 OID 0)
-- Dependencies: 261
-- Name: detalle_oc_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.detalle_oc_id_seq OWNED BY public.detalle_oc.id;


--
-- TOC entry 268 (class 1259 OID 17556)
-- Name: detalle_ov; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.detalle_ov (
    id integer NOT NULL,
    orden_id integer NOT NULL,
    producto_id integer NOT NULL,
    cantidad numeric(14,3) NOT NULL,
    precio_unitario numeric(14,2) NOT NULL,
    descuento_pct numeric(5,4) NOT NULL,
    descuento_importe numeric(14,2) NOT NULL,
    importe numeric(14,2) NOT NULL,
    costo_unitario numeric(14,4) NOT NULL,
    CONSTRAINT ck_detalle_ov_cantidad CHECK ((cantidad > (0)::numeric))
);


ALTER TABLE public.detalle_ov OWNER TO techsupply;

--
-- TOC entry 267 (class 1259 OID 17555)
-- Name: detalle_ov_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.detalle_ov_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.detalle_ov_id_seq OWNER TO techsupply;

--
-- TOC entry 5527 (class 0 OID 0)
-- Dependencies: 267
-- Name: detalle_ov_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.detalle_ov_id_seq OWNED BY public.detalle_ov.id;


--
-- TOC entry 282 (class 1259 OID 17743)
-- Name: detalle_recepcion; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.detalle_recepcion (
    id integer NOT NULL,
    recepcion_id integer NOT NULL,
    detalle_oc_id integer NOT NULL,
    producto_id integer NOT NULL,
    cantidad numeric(14,3) NOT NULL,
    costo_unitario numeric(14,4) NOT NULL,
    CONSTRAINT ck_detalle_recepcion_cantidad CHECK ((cantidad > (0)::numeric))
);


ALTER TABLE public.detalle_recepcion OWNER TO techsupply;

--
-- TOC entry 281 (class 1259 OID 17742)
-- Name: detalle_recepcion_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.detalle_recepcion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.detalle_recepcion_id_seq OWNER TO techsupply;

--
-- TOC entry 5528 (class 0 OID 0)
-- Dependencies: 281
-- Name: detalle_recepcion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.detalle_recepcion_id_seq OWNED BY public.detalle_recepcion.id;


--
-- TOC entry 260 (class 1259 OID 17421)
-- Name: empleado; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.empleado (
    numero character varying(20) NOT NULL,
    nombre character varying(150) NOT NULL,
    rfc character varying(13) NOT NULL,
    correo character varying(120),
    telefono character varying(20),
    departamento character varying(60) NOT NULL,
    puesto character varying(80) NOT NULL,
    sede character varying(100),
    salario_mensual numeric(14,2) NOT NULL,
    fecha_ingreso date NOT NULL,
    usuario_id integer,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.empleado OWNER TO techsupply;

--
-- TOC entry 259 (class 1259 OID 17420)
-- Name: empleado_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.empleado_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.empleado_id_seq OWNER TO techsupply;

--
-- TOC entry 5529 (class 0 OID 0)
-- Dependencies: 259
-- Name: empleado_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.empleado_id_seq OWNED BY public.empleado.id;


--
-- TOC entry 244 (class 1259 OID 17168)
-- Name: envio_notificacion; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.envio_notificacion (
    id integer NOT NULL,
    usuario_id integer,
    evento character varying(60) NOT NULL,
    canal character varying(10) NOT NULL,
    destino character varying(120) NOT NULL,
    asunto character varying(200) NOT NULL,
    cuerpo text NOT NULL,
    estado character varying(12) NOT NULL,
    intentos integer NOT NULL,
    ultimo_error text,
    proximo_intento timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL,
    enviado_en timestamp with time zone
);


ALTER TABLE public.envio_notificacion OWNER TO techsupply;

--
-- TOC entry 243 (class 1259 OID 17167)
-- Name: envio_notificacion_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.envio_notificacion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.envio_notificacion_id_seq OWNER TO techsupply;

--
-- TOC entry 5530 (class 0 OID 0)
-- Dependencies: 243
-- Name: envio_notificacion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.envio_notificacion_id_seq OWNED BY public.envio_notificacion.id;


--
-- TOC entry 250 (class 1259 OID 17240)
-- Name: existencia; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.existencia (
    id integer NOT NULL,
    producto_id integer NOT NULL,
    almacen_id integer NOT NULL,
    cantidad numeric(14,3) NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_existencia_no_negativa CHECK ((cantidad >= (0)::numeric))
);


ALTER TABLE public.existencia OWNER TO techsupply;

--
-- TOC entry 249 (class 1259 OID 17239)
-- Name: existencia_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.existencia_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.existencia_id_seq OWNER TO techsupply;

--
-- TOC entry 5531 (class 0 OID 0)
-- Dependencies: 249
-- Name: existencia_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.existencia_id_seq OWNED BY public.existencia.id;


--
-- TOC entry 270 (class 1259 OID 17585)
-- Name: factura; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.factura (
    id integer NOT NULL,
    folio character varying(20),
    orden_venta_id integer NOT NULL,
    cliente_id integer NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    subtotal numeric(14,2) NOT NULL,
    impuestos numeric(14,2) NOT NULL,
    total numeric(14,2) NOT NULL,
    estado character varying(12) NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.factura OWNER TO techsupply;

--
-- TOC entry 269 (class 1259 OID 17584)
-- Name: factura_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.factura_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.factura_id_seq OWNER TO techsupply;

--
-- TOC entry 5532 (class 0 OID 0)
-- Dependencies: 269
-- Name: factura_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.factura_id_seq OWNED BY public.factura.id;


--
-- TOC entry 252 (class 1259 OID 17268)
-- Name: movimiento_inventario; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.movimiento_inventario (
    id integer NOT NULL,
    fecha timestamp with time zone DEFAULT now() NOT NULL,
    producto_id integer NOT NULL,
    almacen_id integer NOT NULL,
    tipo character varying(10) NOT NULL,
    cantidad numeric(14,3) NOT NULL,
    costo_unitario numeric(14,4) NOT NULL,
    existencia_resultante numeric(14,3) NOT NULL,
    motivo character varying(200) NOT NULL,
    referencia_tipo character varying(30),
    referencia_id integer,
    usuario_id integer
);


ALTER TABLE public.movimiento_inventario OWNER TO techsupply;

--
-- TOC entry 251 (class 1259 OID 17267)
-- Name: movimiento_inventario_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.movimiento_inventario_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.movimiento_inventario_id_seq OWNER TO techsupply;

--
-- TOC entry 5533 (class 0 OID 0)
-- Dependencies: 251
-- Name: movimiento_inventario_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.movimiento_inventario_id_seq OWNED BY public.movimiento_inventario.id;


--
-- TOC entry 272 (class 1259 OID 17618)
-- Name: movimiento_poliza; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.movimiento_poliza (
    id integer NOT NULL,
    poliza_id integer NOT NULL,
    cuenta_id integer NOT NULL,
    cargo numeric(14,2) NOT NULL,
    abono numeric(14,2) NOT NULL,
    CONSTRAINT ck_movimiento_poliza CHECK (((cargo >= (0)::numeric) AND (abono >= (0)::numeric) AND ((cargo > (0)::numeric) OR (abono > (0)::numeric))))
);


ALTER TABLE public.movimiento_poliza OWNER TO techsupply;

--
-- TOC entry 271 (class 1259 OID 17617)
-- Name: movimiento_poliza_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.movimiento_poliza_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.movimiento_poliza_id_seq OWNER TO techsupply;

--
-- TOC entry 5534 (class 0 OID 0)
-- Dependencies: 271
-- Name: movimiento_poliza_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.movimiento_poliza_id_seq OWNED BY public.movimiento_poliza.id;


--
-- TOC entry 280 (class 1259 OID 17720)
-- Name: nomina; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.nomina (
    id integer NOT NULL,
    folio character varying(20),
    periodo_inicio date NOT NULL,
    periodo_fin date NOT NULL,
    fecha_pago date NOT NULL,
    total numeric(14,2) NOT NULL,
    poliza_id integer,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.nomina OWNER TO techsupply;

--
-- TOC entry 279 (class 1259 OID 17719)
-- Name: nomina_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.nomina_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.nomina_id_seq OWNER TO techsupply;

--
-- TOC entry 5535 (class 0 OID 0)
-- Dependencies: 279
-- Name: nomina_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.nomina_id_seq OWNED BY public.nomina.id;


--
-- TOC entry 242 (class 1259 OID 17144)
-- Name: notificacion; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.notificacion (
    id integer NOT NULL,
    usuario_id integer NOT NULL,
    evento character varying(60) NOT NULL,
    titulo character varying(200) NOT NULL,
    mensaje text NOT NULL,
    enlace character varying(200),
    leida boolean NOT NULL,
    creada_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.notificacion OWNER TO techsupply;

--
-- TOC entry 241 (class 1259 OID 17143)
-- Name: notificacion_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.notificacion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.notificacion_id_seq OWNER TO techsupply;

--
-- TOC entry 5536 (class 0 OID 0)
-- Dependencies: 241
-- Name: notificacion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.notificacion_id_seq OWNED BY public.notificacion.id;


--
-- TOC entry 254 (class 1259 OID 17304)
-- Name: orden_compra; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.orden_compra (
    id integer NOT NULL,
    folio character varying(20),
    proveedor_id integer NOT NULL,
    almacen_id integer NOT NULL,
    estado character varying(20) NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    fecha_entrega_estimada date,
    subtotal numeric(14,2) NOT NULL,
    impuestos numeric(14,2) NOT NULL,
    total numeric(14,2) NOT NULL,
    notas text,
    creado_por integer,
    aprobado_por integer,
    version integer NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.orden_compra OWNER TO techsupply;

--
-- TOC entry 253 (class 1259 OID 17303)
-- Name: orden_compra_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.orden_compra_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.orden_compra_id_seq OWNER TO techsupply;

--
-- TOC entry 5537 (class 0 OID 0)
-- Dependencies: 253
-- Name: orden_compra_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.orden_compra_id_seq OWNED BY public.orden_compra.id;


--
-- TOC entry 256 (class 1259 OID 17350)
-- Name: orden_venta; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.orden_venta (
    id integer NOT NULL,
    folio character varying(20),
    cliente_id integer NOT NULL,
    almacen_id integer NOT NULL,
    vendedor_id integer,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    estado character varying(12) NOT NULL,
    subtotal numeric(14,2) NOT NULL,
    descuento numeric(14,2) NOT NULL,
    impuestos numeric(14,2) NOT NULL,
    total numeric(14,2) NOT NULL,
    costo_total numeric(14,2) NOT NULL,
    notas text,
    clave_idempotencia character varying(64),
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.orden_venta OWNER TO techsupply;

--
-- TOC entry 255 (class 1259 OID 17349)
-- Name: orden_venta_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.orden_venta_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.orden_venta_id_seq OWNER TO techsupply;

--
-- TOC entry 5538 (class 0 OID 0)
-- Dependencies: 255
-- Name: orden_venta_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.orden_venta_id_seq OWNED BY public.orden_venta.id;


--
-- TOC entry 288 (class 1259 OID 17836)
-- Name: pago; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.pago (
    id integer NOT NULL,
    tipo character varying(6) NOT NULL,
    cuenta_por_pagar_id integer,
    cuenta_por_cobrar_id integer,
    monto numeric(14,2) NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    metodo character varying(20) NOT NULL,
    referencia character varying(60),
    clave_idempotencia character varying(64),
    poliza_id integer,
    usuario_id integer,
    creado_en timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_pago_destino CHECK (((cuenta_por_pagar_id IS NULL) <> (cuenta_por_cobrar_id IS NULL))),
    CONSTRAINT ck_pago_monto CHECK ((monto > (0)::numeric))
);


ALTER TABLE public.pago OWNER TO techsupply;

--
-- TOC entry 287 (class 1259 OID 17835)
-- Name: pago_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.pago_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pago_id_seq OWNER TO techsupply;

--
-- TOC entry 5539 (class 0 OID 0)
-- Dependencies: 287
-- Name: pago_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.pago_id_seq OWNED BY public.pago.id;


--
-- TOC entry 222 (class 1259 OID 16903)
-- Name: permiso; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.permiso (
    id integer NOT NULL,
    codigo character varying(60) NOT NULL,
    descripcion character varying(200) NOT NULL
);


ALTER TABLE public.permiso OWNER TO techsupply;

--
-- TOC entry 221 (class 1259 OID 16902)
-- Name: permiso_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.permiso_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.permiso_id_seq OWNER TO techsupply;

--
-- TOC entry 5540 (class 0 OID 0)
-- Dependencies: 221
-- Name: permiso_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.permiso_id_seq OWNED BY public.permiso.id;


--
-- TOC entry 226 (class 1259 OID 16935)
-- Name: plantilla_mensaje; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.plantilla_mensaje (
    id integer NOT NULL,
    evento character varying(60) NOT NULL,
    asunto character varying(200) NOT NULL,
    cuerpo text NOT NULL,
    canales character varying(40) NOT NULL
);


ALTER TABLE public.plantilla_mensaje OWNER TO techsupply;

--
-- TOC entry 225 (class 1259 OID 16934)
-- Name: plantilla_mensaje_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.plantilla_mensaje_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.plantilla_mensaje_id_seq OWNER TO techsupply;

--
-- TOC entry 5541 (class 0 OID 0)
-- Dependencies: 225
-- Name: plantilla_mensaje_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.plantilla_mensaje_id_seq OWNED BY public.plantilla_mensaje.id;


--
-- TOC entry 258 (class 1259 OID 17395)
-- Name: poliza; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.poliza (
    id integer NOT NULL,
    folio character varying(20),
    tipo character varying(10) NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    concepto character varying(250) NOT NULL,
    referencia_tipo character varying(30),
    referencia_id integer,
    usuario_id integer,
    total numeric(14,2) NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.poliza OWNER TO techsupply;

--
-- TOC entry 257 (class 1259 OID 17394)
-- Name: poliza_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.poliza_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.poliza_id_seq OWNER TO techsupply;

--
-- TOC entry 5542 (class 0 OID 0)
-- Dependencies: 257
-- Name: poliza_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.poliza_id_seq OWNED BY public.poliza.id;


--
-- TOC entry 239 (class 1259 OID 17090)
-- Name: producto; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.producto (
    sku character varying(40) NOT NULL,
    nombre character varying(150) NOT NULL,
    descripcion text,
    categoria character varying(60) NOT NULL,
    unidad character varying(10) NOT NULL,
    precio_venta numeric(14,2) NOT NULL,
    costo_promedio numeric(14,4) NOT NULL,
    stock_minimo numeric(14,3) NOT NULL,
    proveedor_id integer,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_producto_precio CHECK ((precio_venta >= (0)::numeric)),
    CONSTRAINT ck_producto_stock_minimo CHECK ((stock_minimo >= (0)::numeric))
);


ALTER TABLE public.producto OWNER TO techsupply;

--
-- TOC entry 238 (class 1259 OID 17089)
-- Name: producto_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.producto_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.producto_id_seq OWNER TO techsupply;

--
-- TOC entry 5543 (class 0 OID 0)
-- Dependencies: 238
-- Name: producto_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.producto_id_seq OWNED BY public.producto.id;


--
-- TOC entry 230 (class 1259 OID 16972)
-- Name: proveedor; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.proveedor (
    rfc character varying(13) NOT NULL,
    razon_social character varying(150) NOT NULL,
    contacto character varying(120),
    correo character varying(120),
    telefono character varying(20),
    direccion character varying(200),
    dias_credito integer NOT NULL,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.proveedor OWNER TO techsupply;

--
-- TOC entry 229 (class 1259 OID 16971)
-- Name: proveedor_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.proveedor_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.proveedor_id_seq OWNER TO techsupply;

--
-- TOC entry 5544 (class 0 OID 0)
-- Dependencies: 229
-- Name: proveedor_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.proveedor_id_seq OWNED BY public.proveedor.id;


--
-- TOC entry 266 (class 1259 OID 17523)
-- Name: recepcion; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.recepcion (
    id integer NOT NULL,
    folio character varying(20),
    orden_id integer NOT NULL,
    almacen_id integer NOT NULL,
    fecha timestamp with time zone DEFAULT now() NOT NULL,
    usuario_id integer,
    notas text,
    total numeric(14,2) NOT NULL
);


ALTER TABLE public.recepcion OWNER TO techsupply;

--
-- TOC entry 265 (class 1259 OID 17522)
-- Name: recepcion_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.recepcion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.recepcion_id_seq OWNER TO techsupply;

--
-- TOC entry 5545 (class 0 OID 0)
-- Dependencies: 265
-- Name: recepcion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.recepcion_id_seq OWNED BY public.recepcion.id;


--
-- TOC entry 220 (class 1259 OID 16882)
-- Name: registro_auditoria; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.registro_auditoria (
    id bigint NOT NULL,
    fecha timestamp with time zone DEFAULT now() NOT NULL,
    usuario_id integer,
    usuario_nombre character varying(120),
    ip character varying(64),
    accion character varying(20) NOT NULL,
    entidad character varying(60) NOT NULL,
    id_entidad character varying(40),
    valor_anterior jsonb,
    valor_nuevo jsonb
);


ALTER TABLE public.registro_auditoria OWNER TO techsupply;

--
-- TOC entry 219 (class 1259 OID 16881)
-- Name: registro_auditoria_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.registro_auditoria_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.registro_auditoria_id_seq OWNER TO techsupply;

--
-- TOC entry 5546 (class 0 OID 0)
-- Dependencies: 219
-- Name: registro_auditoria_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.registro_auditoria_id_seq OWNED BY public.registro_auditoria.id;


--
-- TOC entry 248 (class 1259 OID 17216)
-- Name: reporte_programado; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.reporte_programado (
    id integer NOT NULL,
    reporte_id character varying(60) NOT NULL,
    parametros jsonb NOT NULL,
    formato character varying(5) NOT NULL,
    frecuencia character varying(10) NOT NULL,
    destinatarios jsonb NOT NULL,
    proximo_envio timestamp with time zone NOT NULL,
    activo boolean NOT NULL,
    creado_por integer,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.reporte_programado OWNER TO techsupply;

--
-- TOC entry 247 (class 1259 OID 17215)
-- Name: reporte_programado_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.reporte_programado_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.reporte_programado_id_seq OWNER TO techsupply;

--
-- TOC entry 5547 (class 0 OID 0)
-- Dependencies: 247
-- Name: reporte_programado_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.reporte_programado_id_seq OWNED BY public.reporte_programado.id;


--
-- TOC entry 264 (class 1259 OID 17485)
-- Name: requisicion; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.requisicion (
    id integer NOT NULL,
    folio character varying(20),
    solicitante_id integer NOT NULL,
    producto_id integer NOT NULL,
    cantidad numeric(14,3) NOT NULL,
    justificacion character varying(300) NOT NULL,
    estado character varying(12) NOT NULL,
    orden_compra_id integer,
    resuelto_por integer,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.requisicion OWNER TO techsupply;

--
-- TOC entry 263 (class 1259 OID 17484)
-- Name: requisicion_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.requisicion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.requisicion_id_seq OWNER TO techsupply;

--
-- TOC entry 5548 (class 0 OID 0)
-- Dependencies: 263
-- Name: requisicion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.requisicion_id_seq OWNED BY public.requisicion.id;


--
-- TOC entry 224 (class 1259 OID 16915)
-- Name: rol; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.rol (
    nombre character varying(40) NOT NULL,
    descripcion character varying(200) NOT NULL,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.rol OWNER TO techsupply;

--
-- TOC entry 223 (class 1259 OID 16914)
-- Name: rol_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.rol_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.rol_id_seq OWNER TO techsupply;

--
-- TOC entry 5549 (class 0 OID 0)
-- Dependencies: 223
-- Name: rol_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.rol_id_seq OWNED BY public.rol.id;


--
-- TOC entry 235 (class 1259 OID 17041)
-- Name: rol_permiso; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.rol_permiso (
    rol_id integer NOT NULL,
    permiso_id integer NOT NULL
);


ALTER TABLE public.rol_permiso OWNER TO techsupply;

--
-- TOC entry 240 (class 1259 OID 17125)
-- Name: sesion; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.sesion (
    id character varying(36) NOT NULL,
    usuario_id integer NOT NULL,
    creada_en timestamp with time zone DEFAULT now() NOT NULL,
    ultimo_uso timestamp with time zone DEFAULT now() NOT NULL,
    cerrada_en timestamp with time zone,
    motivo_cierre character varying(30),
    ip character varying(64),
    csrf character varying(64) NOT NULL
);


ALTER TABLE public.sesion OWNER TO techsupply;

--
-- TOC entry 278 (class 1259 OID 17692)
-- Name: solicitud_vacaciones; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.solicitud_vacaciones (
    id integer NOT NULL,
    empleado_id integer NOT NULL,
    fecha_inicio date NOT NULL,
    fecha_fin date NOT NULL,
    dias integer NOT NULL,
    estado character varying(10) NOT NULL,
    comentario character varying(300),
    resuelto_por integer,
    creado_en timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_vacaciones_fechas CHECK ((fecha_fin >= fecha_inicio))
);


ALTER TABLE public.solicitud_vacaciones OWNER TO techsupply;

--
-- TOC entry 277 (class 1259 OID 17691)
-- Name: solicitud_vacaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.solicitud_vacaciones_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.solicitud_vacaciones_id_seq OWNER TO techsupply;

--
-- TOC entry 5550 (class 0 OID 0)
-- Dependencies: 277
-- Name: solicitud_vacaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.solicitud_vacaciones_id_seq OWNED BY public.solicitud_vacaciones.id;


--
-- TOC entry 237 (class 1259 OID 17059)
-- Name: usuario; Type: TABLE; Schema: public; Owner: techsupply
--

CREATE TABLE public.usuario (
    usuario character varying(40) NOT NULL,
    nombre character varying(120) NOT NULL,
    correo character varying(120) NOT NULL,
    telefono character varying(20),
    password_hash character varying(100) NOT NULL,
    rol_id integer NOT NULL,
    intentos_fallidos integer NOT NULL,
    bloqueado_hasta timestamp with time zone,
    ultimo_acceso timestamp with time zone,
    recibir_email boolean NOT NULL,
    recibir_sms boolean NOT NULL,
    id integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    actualizado_en timestamp with time zone DEFAULT now() NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.usuario OWNER TO techsupply;

--
-- TOC entry 236 (class 1259 OID 17058)
-- Name: usuario_id_seq; Type: SEQUENCE; Schema: public; Owner: techsupply
--

CREATE SEQUENCE public.usuario_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.usuario_id_seq OWNER TO techsupply;

--
-- TOC entry 5551 (class 0 OID 0)
-- Dependencies: 236
-- Name: usuario_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: techsupply
--

ALTER SEQUENCE public.usuario_id_seq OWNED BY public.usuario.id;


--
-- TOC entry 5039 (class 2604 OID 16954)
-- Name: almacen id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.almacen ALTER COLUMN id SET DEFAULT nextval('public.almacen_id_seq'::regclass);


--
-- TOC entry 5076 (class 2604 OID 17198)
-- Name: archivo_reporte id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.archivo_reporte ALTER COLUMN id SET DEFAULT nextval('public.archivo_reporte_id_seq'::regclass);


--
-- TOC entry 5110 (class 2604 OID 17676)
-- Name: asistencia id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.asistencia ALTER COLUMN id SET DEFAULT nextval('public.asistencia_id_seq'::regclass);


--
-- TOC entry 5049 (class 2604 OID 16999)
-- Name: cliente id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cliente ALTER COLUMN id SET DEFAULT nextval('public.cliente_id_seq'::regclass);


--
-- TOC entry 5054 (class 2604 OID 17023)
-- Name: cuenta_contable id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_contable ALTER COLUMN id SET DEFAULT nextval('public.cuenta_contable_id_seq'::regclass);


--
-- TOC entry 5108 (class 2604 OID 17646)
-- Name: cuenta_por_cobrar id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_cobrar ALTER COLUMN id SET DEFAULT nextval('public.cuenta_por_cobrar_id_seq'::regclass);


--
-- TOC entry 5116 (class 2604 OID 17776)
-- Name: cuenta_por_pagar id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_pagar ALTER COLUMN id SET DEFAULT nextval('public.cuenta_por_pagar_id_seq'::regclass);


--
-- TOC entry 5118 (class 2604 OID 17812)
-- Name: detalle_nomina id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_nomina ALTER COLUMN id SET DEFAULT nextval('public.detalle_nomina_id_seq'::regclass);


--
-- TOC entry 5098 (class 2604 OID 17460)
-- Name: detalle_oc id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_oc ALTER COLUMN id SET DEFAULT nextval('public.detalle_oc_id_seq'::regclass);


--
-- TOC entry 5103 (class 2604 OID 17559)
-- Name: detalle_ov id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_ov ALTER COLUMN id SET DEFAULT nextval('public.detalle_ov_id_seq'::regclass);


--
-- TOC entry 5115 (class 2604 OID 17746)
-- Name: detalle_recepcion id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_recepcion ALTER COLUMN id SET DEFAULT nextval('public.detalle_recepcion_id_seq'::regclass);


--
-- TOC entry 5093 (class 2604 OID 17424)
-- Name: empleado id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.empleado ALTER COLUMN id SET DEFAULT nextval('public.empleado_id_seq'::regclass);


--
-- TOC entry 5073 (class 2604 OID 17171)
-- Name: envio_notificacion id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.envio_notificacion ALTER COLUMN id SET DEFAULT nextval('public.envio_notificacion_id_seq'::regclass);


--
-- TOC entry 5080 (class 2604 OID 17243)
-- Name: existencia id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.existencia ALTER COLUMN id SET DEFAULT nextval('public.existencia_id_seq'::regclass);


--
-- TOC entry 5104 (class 2604 OID 17588)
-- Name: factura id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.factura ALTER COLUMN id SET DEFAULT nextval('public.factura_id_seq'::regclass);


--
-- TOC entry 5082 (class 2604 OID 17271)
-- Name: movimiento_inventario id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_inventario ALTER COLUMN id SET DEFAULT nextval('public.movimiento_inventario_id_seq'::regclass);


--
-- TOC entry 5107 (class 2604 OID 17621)
-- Name: movimiento_poliza id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_poliza ALTER COLUMN id SET DEFAULT nextval('public.movimiento_poliza_id_seq'::regclass);


--
-- TOC entry 5113 (class 2604 OID 17723)
-- Name: nomina id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.nomina ALTER COLUMN id SET DEFAULT nextval('public.nomina_id_seq'::regclass);


--
-- TOC entry 5071 (class 2604 OID 17147)
-- Name: notificacion id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.notificacion ALTER COLUMN id SET DEFAULT nextval('public.notificacion_id_seq'::regclass);


--
-- TOC entry 5084 (class 2604 OID 17307)
-- Name: orden_compra id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra ALTER COLUMN id SET DEFAULT nextval('public.orden_compra_id_seq'::regclass);


--
-- TOC entry 5087 (class 2604 OID 17353)
-- Name: orden_venta id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta ALTER COLUMN id SET DEFAULT nextval('public.orden_venta_id_seq'::regclass);


--
-- TOC entry 5119 (class 2604 OID 17839)
-- Name: pago id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago ALTER COLUMN id SET DEFAULT nextval('public.pago_id_seq'::regclass);


--
-- TOC entry 5032 (class 2604 OID 16906)
-- Name: permiso id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.permiso ALTER COLUMN id SET DEFAULT nextval('public.permiso_id_seq'::regclass);


--
-- TOC entry 5038 (class 2604 OID 16938)
-- Name: plantilla_mensaje id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.plantilla_mensaje ALTER COLUMN id SET DEFAULT nextval('public.plantilla_mensaje_id_seq'::regclass);


--
-- TOC entry 5090 (class 2604 OID 17398)
-- Name: poliza id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.poliza ALTER COLUMN id SET DEFAULT nextval('public.poliza_id_seq'::regclass);


--
-- TOC entry 5064 (class 2604 OID 17093)
-- Name: producto id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.producto ALTER COLUMN id SET DEFAULT nextval('public.producto_id_seq'::regclass);


--
-- TOC entry 5044 (class 2604 OID 16975)
-- Name: proveedor id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.proveedor ALTER COLUMN id SET DEFAULT nextval('public.proveedor_id_seq'::regclass);


--
-- TOC entry 5101 (class 2604 OID 17526)
-- Name: recepcion id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.recepcion ALTER COLUMN id SET DEFAULT nextval('public.recepcion_id_seq'::regclass);


--
-- TOC entry 5030 (class 2604 OID 16885)
-- Name: registro_auditoria id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.registro_auditoria ALTER COLUMN id SET DEFAULT nextval('public.registro_auditoria_id_seq'::regclass);


--
-- TOC entry 5078 (class 2604 OID 17219)
-- Name: reporte_programado id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.reporte_programado ALTER COLUMN id SET DEFAULT nextval('public.reporte_programado_id_seq'::regclass);


--
-- TOC entry 5099 (class 2604 OID 17488)
-- Name: requisicion id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion ALTER COLUMN id SET DEFAULT nextval('public.requisicion_id_seq'::regclass);


--
-- TOC entry 5033 (class 2604 OID 16918)
-- Name: rol id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.rol ALTER COLUMN id SET DEFAULT nextval('public.rol_id_seq'::regclass);


--
-- TOC entry 5111 (class 2604 OID 17695)
-- Name: solicitud_vacaciones id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.solicitud_vacaciones ALTER COLUMN id SET DEFAULT nextval('public.solicitud_vacaciones_id_seq'::regclass);


--
-- TOC entry 5059 (class 2604 OID 17062)
-- Name: usuario id; Type: DEFAULT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.usuario ALTER COLUMN id SET DEFAULT nextval('public.usuario_id_seq'::regclass);


--
-- TOC entry 5155 (class 2606 OID 16970)
-- Name: almacen almacen_codigo_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.almacen
    ADD CONSTRAINT almacen_codigo_key UNIQUE (codigo);


--
-- TOC entry 5157 (class 2606 OID 16968)
-- Name: almacen almacen_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.almacen
    ADD CONSTRAINT almacen_pkey PRIMARY KEY (id);


--
-- TOC entry 5194 (class 2606 OID 17209)
-- Name: archivo_reporte archivo_reporte_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.archivo_reporte
    ADD CONSTRAINT archivo_reporte_pkey PRIMARY KEY (id);


--
-- TOC entry 5277 (class 2606 OID 17681)
-- Name: asistencia asistencia_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.asistencia
    ADD CONSTRAINT asistencia_pkey PRIMARY KEY (id);


--
-- TOC entry 5164 (class 2606 OID 17016)
-- Name: cliente cliente_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cliente
    ADD CONSTRAINT cliente_pkey PRIMARY KEY (id);


--
-- TOC entry 5168 (class 2606 OID 17040)
-- Name: cuenta_contable cuenta_contable_codigo_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_contable
    ADD CONSTRAINT cuenta_contable_codigo_key UNIQUE (codigo);


--
-- TOC entry 5170 (class 2606 OID 17038)
-- Name: cuenta_contable cuenta_contable_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_contable
    ADD CONSTRAINT cuenta_contable_pkey PRIMARY KEY (id);


--
-- TOC entry 5272 (class 2606 OID 17658)
-- Name: cuenta_por_cobrar cuenta_por_cobrar_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_cobrar
    ADD CONSTRAINT cuenta_por_cobrar_pkey PRIMARY KEY (id);


--
-- TOC entry 5296 (class 2606 OID 17789)
-- Name: cuenta_por_pagar cuenta_por_pagar_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_pagar
    ADD CONSTRAINT cuenta_por_pagar_pkey PRIMARY KEY (id);


--
-- TOC entry 5301 (class 2606 OID 17823)
-- Name: detalle_nomina detalle_nomina_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_nomina
    ADD CONSTRAINT detalle_nomina_pkey PRIMARY KEY (id);


--
-- TOC entry 5243 (class 2606 OID 17471)
-- Name: detalle_oc detalle_oc_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_oc
    ADD CONSTRAINT detalle_oc_pkey PRIMARY KEY (id);


--
-- TOC entry 5257 (class 2606 OID 17571)
-- Name: detalle_ov detalle_ov_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_ov
    ADD CONSTRAINT detalle_ov_pkey PRIMARY KEY (id);


--
-- TOC entry 5293 (class 2606 OID 17755)
-- Name: detalle_recepcion detalle_recepcion_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_recepcion
    ADD CONSTRAINT detalle_recepcion_pkey PRIMARY KEY (id);


--
-- TOC entry 5235 (class 2606 OID 17446)
-- Name: empleado empleado_numero_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.empleado
    ADD CONSTRAINT empleado_numero_key UNIQUE (numero);


--
-- TOC entry 5237 (class 2606 OID 17444)
-- Name: empleado empleado_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.empleado
    ADD CONSTRAINT empleado_pkey PRIMARY KEY (id);


--
-- TOC entry 5239 (class 2606 OID 17448)
-- Name: empleado empleado_usuario_id_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.empleado
    ADD CONSTRAINT empleado_usuario_id_key UNIQUE (usuario_id);


--
-- TOC entry 5191 (class 2606 OID 17187)
-- Name: envio_notificacion envio_notificacion_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.envio_notificacion
    ADD CONSTRAINT envio_notificacion_pkey PRIMARY KEY (id);


--
-- TOC entry 5198 (class 2606 OID 17252)
-- Name: existencia existencia_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.existencia
    ADD CONSTRAINT existencia_pkey PRIMARY KEY (id);


--
-- TOC entry 5261 (class 2606 OID 17603)
-- Name: factura factura_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.factura
    ADD CONSTRAINT factura_folio_key UNIQUE (folio);


--
-- TOC entry 5263 (class 2606 OID 17605)
-- Name: factura factura_orden_venta_id_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.factura
    ADD CONSTRAINT factura_orden_venta_id_key UNIQUE (orden_venta_id);


--
-- TOC entry 5265 (class 2606 OID 17601)
-- Name: factura factura_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.factura
    ADD CONSTRAINT factura_pkey PRIMARY KEY (id);


--
-- TOC entry 5208 (class 2606 OID 17283)
-- Name: movimiento_inventario movimiento_inventario_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_inventario
    ADD CONSTRAINT movimiento_inventario_pkey PRIMARY KEY (id);


--
-- TOC entry 5270 (class 2606 OID 17629)
-- Name: movimiento_poliza movimiento_poliza_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_poliza
    ADD CONSTRAINT movimiento_poliza_pkey PRIMARY KEY (id);


--
-- TOC entry 5287 (class 2606 OID 17736)
-- Name: nomina nomina_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.nomina
    ADD CONSTRAINT nomina_folio_key UNIQUE (folio);


--
-- TOC entry 5289 (class 2606 OID 17732)
-- Name: nomina nomina_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.nomina
    ADD CONSTRAINT nomina_pkey PRIMARY KEY (id);


--
-- TOC entry 5189 (class 2606 OID 17159)
-- Name: notificacion notificacion_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.notificacion
    ADD CONSTRAINT notificacion_pkey PRIMARY KEY (id);


--
-- TOC entry 5213 (class 2606 OID 17325)
-- Name: orden_compra orden_compra_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra
    ADD CONSTRAINT orden_compra_folio_key UNIQUE (folio);


--
-- TOC entry 5215 (class 2606 OID 17323)
-- Name: orden_compra orden_compra_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra
    ADD CONSTRAINT orden_compra_pkey PRIMARY KEY (id);


--
-- TOC entry 5221 (class 2606 OID 17374)
-- Name: orden_venta orden_venta_clave_idempotencia_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta
    ADD CONSTRAINT orden_venta_clave_idempotencia_key UNIQUE (clave_idempotencia);


--
-- TOC entry 5223 (class 2606 OID 17372)
-- Name: orden_venta orden_venta_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta
    ADD CONSTRAINT orden_venta_folio_key UNIQUE (folio);


--
-- TOC entry 5225 (class 2606 OID 17370)
-- Name: orden_venta orden_venta_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta
    ADD CONSTRAINT orden_venta_pkey PRIMARY KEY (id);


--
-- TOC entry 5306 (class 2606 OID 17853)
-- Name: pago pago_clave_idempotencia_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_clave_idempotencia_key UNIQUE (clave_idempotencia);


--
-- TOC entry 5308 (class 2606 OID 17851)
-- Name: pago pago_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_pkey PRIMARY KEY (id);


--
-- TOC entry 5143 (class 2606 OID 16913)
-- Name: permiso permiso_codigo_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.permiso
    ADD CONSTRAINT permiso_codigo_key UNIQUE (codigo);


--
-- TOC entry 5145 (class 2606 OID 16911)
-- Name: permiso permiso_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.permiso
    ADD CONSTRAINT permiso_pkey PRIMARY KEY (id);


--
-- TOC entry 5151 (class 2606 OID 16949)
-- Name: plantilla_mensaje plantilla_mensaje_evento_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.plantilla_mensaje
    ADD CONSTRAINT plantilla_mensaje_evento_key UNIQUE (evento);


--
-- TOC entry 5153 (class 2606 OID 16947)
-- Name: plantilla_mensaje plantilla_mensaje_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.plantilla_mensaje
    ADD CONSTRAINT plantilla_mensaje_pkey PRIMARY KEY (id);


--
-- TOC entry 5231 (class 2606 OID 17410)
-- Name: poliza poliza_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.poliza
    ADD CONSTRAINT poliza_folio_key UNIQUE (folio);


--
-- TOC entry 5233 (class 2606 OID 17408)
-- Name: poliza poliza_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.poliza
    ADD CONSTRAINT poliza_pkey PRIMARY KEY (id);


--
-- TOC entry 5182 (class 2606 OID 17115)
-- Name: producto producto_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.producto
    ADD CONSTRAINT producto_pkey PRIMARY KEY (id);


--
-- TOC entry 5160 (class 2606 OID 16991)
-- Name: proveedor proveedor_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.proveedor
    ADD CONSTRAINT proveedor_pkey PRIMARY KEY (id);


--
-- TOC entry 5162 (class 2606 OID 16993)
-- Name: proveedor proveedor_rfc_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.proveedor
    ADD CONSTRAINT proveedor_rfc_key UNIQUE (rfc);


--
-- TOC entry 5253 (class 2606 OID 17538)
-- Name: recepcion recepcion_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.recepcion
    ADD CONSTRAINT recepcion_folio_key UNIQUE (folio);


--
-- TOC entry 5255 (class 2606 OID 17536)
-- Name: recepcion recepcion_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.recepcion
    ADD CONSTRAINT recepcion_pkey PRIMARY KEY (id);


--
-- TOC entry 5141 (class 2606 OID 16894)
-- Name: registro_auditoria registro_auditoria_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.registro_auditoria
    ADD CONSTRAINT registro_auditoria_pkey PRIMARY KEY (id);


--
-- TOC entry 5196 (class 2606 OID 17233)
-- Name: reporte_programado reporte_programado_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.reporte_programado
    ADD CONSTRAINT reporte_programado_pkey PRIMARY KEY (id);


--
-- TOC entry 5248 (class 2606 OID 17500)
-- Name: requisicion requisicion_folio_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion
    ADD CONSTRAINT requisicion_folio_key UNIQUE (folio);


--
-- TOC entry 5250 (class 2606 OID 17498)
-- Name: requisicion requisicion_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion
    ADD CONSTRAINT requisicion_pkey PRIMARY KEY (id);


--
-- TOC entry 5147 (class 2606 OID 16933)
-- Name: rol rol_nombre_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.rol
    ADD CONSTRAINT rol_nombre_key UNIQUE (nombre);


--
-- TOC entry 5172 (class 2606 OID 17047)
-- Name: rol_permiso rol_permiso_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.rol_permiso
    ADD CONSTRAINT rol_permiso_pkey PRIMARY KEY (rol_id, permiso_id);


--
-- TOC entry 5149 (class 2606 OID 16931)
-- Name: rol rol_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.rol
    ADD CONSTRAINT rol_pkey PRIMARY KEY (id);


--
-- TOC entry 5185 (class 2606 OID 17136)
-- Name: sesion sesion_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.sesion
    ADD CONSTRAINT sesion_pkey PRIMARY KEY (id);


--
-- TOC entry 5285 (class 2606 OID 17706)
-- Name: solicitud_vacaciones solicitud_vacaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.solicitud_vacaciones
    ADD CONSTRAINT solicitud_vacaciones_pkey PRIMARY KEY (id);


--
-- TOC entry 5281 (class 2606 OID 17683)
-- Name: asistencia uq_asistencia_dia; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.asistencia
    ADD CONSTRAINT uq_asistencia_dia UNIQUE (empleado_id, fecha);


--
-- TOC entry 5202 (class 2606 OID 17254)
-- Name: existencia uq_existencia_producto_almacen; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.existencia
    ADD CONSTRAINT uq_existencia_producto_almacen UNIQUE (producto_id, almacen_id);


--
-- TOC entry 5291 (class 2606 OID 17734)
-- Name: nomina uq_nomina_periodo; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.nomina
    ADD CONSTRAINT uq_nomina_periodo UNIQUE (periodo_inicio, periodo_fin);


--
-- TOC entry 5174 (class 2606 OID 17081)
-- Name: usuario usuario_pkey; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.usuario
    ADD CONSTRAINT usuario_pkey PRIMARY KEY (id);


--
-- TOC entry 5176 (class 2606 OID 17083)
-- Name: usuario usuario_usuario_key; Type: CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.usuario
    ADD CONSTRAINT usuario_usuario_key UNIQUE (usuario);


--
-- TOC entry 5278 (class 1259 OID 17690)
-- Name: ix_asistencia_empleado_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_asistencia_empleado_id ON public.asistencia USING btree (empleado_id);


--
-- TOC entry 5279 (class 1259 OID 17689)
-- Name: ix_asistencia_fecha; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_asistencia_fecha ON public.asistencia USING btree (fecha);


--
-- TOC entry 5165 (class 1259 OID 17018)
-- Name: ix_cliente_nombre; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cliente_nombre ON public.cliente USING btree (nombre);


--
-- TOC entry 5166 (class 1259 OID 17017)
-- Name: ix_cliente_rfc; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cliente_rfc ON public.cliente USING btree (rfc);


--
-- TOC entry 5273 (class 1259 OID 17670)
-- Name: ix_cuenta_por_cobrar_cliente_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cuenta_por_cobrar_cliente_id ON public.cuenta_por_cobrar USING btree (cliente_id);


--
-- TOC entry 5274 (class 1259 OID 17671)
-- Name: ix_cuenta_por_cobrar_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cuenta_por_cobrar_estado ON public.cuenta_por_cobrar USING btree (estado);


--
-- TOC entry 5275 (class 1259 OID 17669)
-- Name: ix_cuenta_por_cobrar_vencimiento; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cuenta_por_cobrar_vencimiento ON public.cuenta_por_cobrar USING btree (vencimiento);


--
-- TOC entry 5297 (class 1259 OID 17807)
-- Name: ix_cuenta_por_pagar_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cuenta_por_pagar_estado ON public.cuenta_por_pagar USING btree (estado);


--
-- TOC entry 5298 (class 1259 OID 17806)
-- Name: ix_cuenta_por_pagar_proveedor_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cuenta_por_pagar_proveedor_id ON public.cuenta_por_pagar USING btree (proveedor_id);


--
-- TOC entry 5299 (class 1259 OID 17805)
-- Name: ix_cuenta_por_pagar_vencimiento; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_cuenta_por_pagar_vencimiento ON public.cuenta_por_pagar USING btree (vencimiento);


--
-- TOC entry 5302 (class 1259 OID 17834)
-- Name: ix_detalle_nomina_nomina_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_detalle_nomina_nomina_id ON public.detalle_nomina USING btree (nomina_id);


--
-- TOC entry 5244 (class 1259 OID 17482)
-- Name: ix_detalle_oc_orden_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_detalle_oc_orden_id ON public.detalle_oc USING btree (orden_id);


--
-- TOC entry 5245 (class 1259 OID 17483)
-- Name: ix_detalle_oc_producto_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_detalle_oc_producto_id ON public.detalle_oc USING btree (producto_id);


--
-- TOC entry 5258 (class 1259 OID 17583)
-- Name: ix_detalle_ov_orden_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_detalle_ov_orden_id ON public.detalle_ov USING btree (orden_id);


--
-- TOC entry 5259 (class 1259 OID 17582)
-- Name: ix_detalle_ov_producto_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_detalle_ov_producto_id ON public.detalle_ov USING btree (producto_id);


--
-- TOC entry 5294 (class 1259 OID 17771)
-- Name: ix_detalle_recepcion_recepcion_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_detalle_recepcion_recepcion_id ON public.detalle_recepcion USING btree (recepcion_id);


--
-- TOC entry 5240 (class 1259 OID 17455)
-- Name: ix_empleado_departamento; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_empleado_departamento ON public.empleado USING btree (departamento);


--
-- TOC entry 5241 (class 1259 OID 17454)
-- Name: ix_empleado_nombre; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_empleado_nombre ON public.empleado USING btree (nombre);


--
-- TOC entry 5192 (class 1259 OID 17193)
-- Name: ix_envio_notificacion_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_envio_notificacion_estado ON public.envio_notificacion USING btree (estado);


--
-- TOC entry 5199 (class 1259 OID 17266)
-- Name: ix_existencia_almacen_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_existencia_almacen_id ON public.existencia USING btree (almacen_id);


--
-- TOC entry 5200 (class 1259 OID 17265)
-- Name: ix_existencia_producto_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_existencia_producto_id ON public.existencia USING btree (producto_id);


--
-- TOC entry 5266 (class 1259 OID 17616)
-- Name: ix_factura_cliente_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_factura_cliente_id ON public.factura USING btree (cliente_id);


--
-- TOC entry 5203 (class 1259 OID 17301)
-- Name: ix_movimiento_inventario_almacen_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_movimiento_inventario_almacen_id ON public.movimiento_inventario USING btree (almacen_id);


--
-- TOC entry 5204 (class 1259 OID 17299)
-- Name: ix_movimiento_inventario_fecha; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_movimiento_inventario_fecha ON public.movimiento_inventario USING btree (fecha);


--
-- TOC entry 5205 (class 1259 OID 17302)
-- Name: ix_movimiento_inventario_producto_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_movimiento_inventario_producto_id ON public.movimiento_inventario USING btree (producto_id);


--
-- TOC entry 5206 (class 1259 OID 17300)
-- Name: ix_movimiento_inventario_tipo; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_movimiento_inventario_tipo ON public.movimiento_inventario USING btree (tipo);


--
-- TOC entry 5267 (class 1259 OID 17640)
-- Name: ix_movimiento_poliza_cuenta_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_movimiento_poliza_cuenta_id ON public.movimiento_poliza USING btree (cuenta_id);


--
-- TOC entry 5268 (class 1259 OID 17641)
-- Name: ix_movimiento_poliza_poliza_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_movimiento_poliza_poliza_id ON public.movimiento_poliza USING btree (poliza_id);


--
-- TOC entry 5186 (class 1259 OID 17166)
-- Name: ix_notificacion_leida; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_notificacion_leida ON public.notificacion USING btree (leida);


--
-- TOC entry 5187 (class 1259 OID 17165)
-- Name: ix_notificacion_usuario_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_notificacion_usuario_id ON public.notificacion USING btree (usuario_id);


--
-- TOC entry 5209 (class 1259 OID 17346)
-- Name: ix_orden_compra_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_compra_estado ON public.orden_compra USING btree (estado);


--
-- TOC entry 5210 (class 1259 OID 17348)
-- Name: ix_orden_compra_fecha; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_compra_fecha ON public.orden_compra USING btree (fecha);


--
-- TOC entry 5211 (class 1259 OID 17347)
-- Name: ix_orden_compra_proveedor_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_compra_proveedor_id ON public.orden_compra USING btree (proveedor_id);


--
-- TOC entry 5216 (class 1259 OID 17393)
-- Name: ix_orden_venta_cliente_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_venta_cliente_id ON public.orden_venta USING btree (cliente_id);


--
-- TOC entry 5217 (class 1259 OID 17390)
-- Name: ix_orden_venta_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_venta_estado ON public.orden_venta USING btree (estado);


--
-- TOC entry 5218 (class 1259 OID 17391)
-- Name: ix_orden_venta_fecha; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_venta_fecha ON public.orden_venta USING btree (fecha);


--
-- TOC entry 5219 (class 1259 OID 17392)
-- Name: ix_orden_venta_vendedor_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_orden_venta_vendedor_id ON public.orden_venta USING btree (vendedor_id);


--
-- TOC entry 5303 (class 1259 OID 17875)
-- Name: ix_pago_cuenta_por_cobrar_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_pago_cuenta_por_cobrar_id ON public.pago USING btree (cuenta_por_cobrar_id);


--
-- TOC entry 5304 (class 1259 OID 17874)
-- Name: ix_pago_cuenta_por_pagar_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_pago_cuenta_por_pagar_id ON public.pago USING btree (cuenta_por_pagar_id);


--
-- TOC entry 5226 (class 1259 OID 17417)
-- Name: ix_poliza_fecha; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_poliza_fecha ON public.poliza USING btree (fecha);


--
-- TOC entry 5227 (class 1259 OID 17418)
-- Name: ix_poliza_referencia_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_poliza_referencia_id ON public.poliza USING btree (referencia_id);


--
-- TOC entry 5228 (class 1259 OID 17419)
-- Name: ix_poliza_referencia_tipo; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_poliza_referencia_tipo ON public.poliza USING btree (referencia_tipo);


--
-- TOC entry 5229 (class 1259 OID 17416)
-- Name: ix_poliza_tipo; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_poliza_tipo ON public.poliza USING btree (tipo);


--
-- TOC entry 5177 (class 1259 OID 17124)
-- Name: ix_producto_categoria; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_producto_categoria ON public.producto USING btree (categoria);


--
-- TOC entry 5178 (class 1259 OID 17121)
-- Name: ix_producto_nombre; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_producto_nombre ON public.producto USING btree (nombre);


--
-- TOC entry 5179 (class 1259 OID 17123)
-- Name: ix_producto_proveedor_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_producto_proveedor_id ON public.producto USING btree (proveedor_id);


--
-- TOC entry 5180 (class 1259 OID 17122)
-- Name: ix_producto_sku; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE UNIQUE INDEX ix_producto_sku ON public.producto USING btree (sku);


--
-- TOC entry 5158 (class 1259 OID 16994)
-- Name: ix_proveedor_razon_social; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_proveedor_razon_social ON public.proveedor USING btree (razon_social);


--
-- TOC entry 5251 (class 1259 OID 17554)
-- Name: ix_recepcion_orden_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_recepcion_orden_id ON public.recepcion USING btree (orden_id);


--
-- TOC entry 5135 (class 1259 OID 16897)
-- Name: ix_registro_auditoria_accion; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_registro_auditoria_accion ON public.registro_auditoria USING btree (accion);


--
-- TOC entry 5136 (class 1259 OID 16896)
-- Name: ix_registro_auditoria_entidad; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_registro_auditoria_entidad ON public.registro_auditoria USING btree (entidad);


--
-- TOC entry 5137 (class 1259 OID 16898)
-- Name: ix_registro_auditoria_fecha; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_registro_auditoria_fecha ON public.registro_auditoria USING btree (fecha);


--
-- TOC entry 5138 (class 1259 OID 16899)
-- Name: ix_registro_auditoria_id_entidad; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_registro_auditoria_id_entidad ON public.registro_auditoria USING btree (id_entidad);


--
-- TOC entry 5139 (class 1259 OID 16895)
-- Name: ix_registro_auditoria_usuario_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_registro_auditoria_usuario_id ON public.registro_auditoria USING btree (usuario_id);


--
-- TOC entry 5246 (class 1259 OID 17521)
-- Name: ix_requisicion_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_requisicion_estado ON public.requisicion USING btree (estado);


--
-- TOC entry 5183 (class 1259 OID 17142)
-- Name: ix_sesion_usuario_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_sesion_usuario_id ON public.sesion USING btree (usuario_id);


--
-- TOC entry 5282 (class 1259 OID 17717)
-- Name: ix_solicitud_vacaciones_empleado_id; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_solicitud_vacaciones_empleado_id ON public.solicitud_vacaciones USING btree (empleado_id);


--
-- TOC entry 5283 (class 1259 OID 17718)
-- Name: ix_solicitud_vacaciones_estado; Type: INDEX; Schema: public; Owner: techsupply
--

CREATE INDEX ix_solicitud_vacaciones_estado ON public.solicitud_vacaciones USING btree (estado);


--
-- TOC entry 5365 (class 2620 OID 16901)
-- Name: registro_auditoria trg_auditoria_solo_insercion; Type: TRIGGER; Schema: public; Owner: techsupply
--

CREATE TRIGGER trg_auditoria_solo_insercion BEFORE DELETE OR UPDATE ON public.registro_auditoria FOR EACH ROW EXECUTE FUNCTION public.auditoria_solo_insercion();


--
-- TOC entry 5316 (class 2606 OID 17210)
-- Name: archivo_reporte archivo_reporte_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.archivo_reporte
    ADD CONSTRAINT archivo_reporte_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5349 (class 2606 OID 17684)
-- Name: asistencia asistencia_empleado_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.asistencia
    ADD CONSTRAINT asistencia_empleado_id_fkey FOREIGN KEY (empleado_id) REFERENCES public.empleado(id);


--
-- TOC entry 5347 (class 2606 OID 17659)
-- Name: cuenta_por_cobrar cuenta_por_cobrar_cliente_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_cobrar
    ADD CONSTRAINT cuenta_por_cobrar_cliente_id_fkey FOREIGN KEY (cliente_id) REFERENCES public.cliente(id);


--
-- TOC entry 5348 (class 2606 OID 17664)
-- Name: cuenta_por_cobrar cuenta_por_cobrar_orden_venta_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_cobrar
    ADD CONSTRAINT cuenta_por_cobrar_orden_venta_id_fkey FOREIGN KEY (orden_venta_id) REFERENCES public.orden_venta(id);


--
-- TOC entry 5356 (class 2606 OID 17795)
-- Name: cuenta_por_pagar cuenta_por_pagar_orden_compra_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_pagar
    ADD CONSTRAINT cuenta_por_pagar_orden_compra_id_fkey FOREIGN KEY (orden_compra_id) REFERENCES public.orden_compra(id);


--
-- TOC entry 5357 (class 2606 OID 17790)
-- Name: cuenta_por_pagar cuenta_por_pagar_proveedor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_pagar
    ADD CONSTRAINT cuenta_por_pagar_proveedor_id_fkey FOREIGN KEY (proveedor_id) REFERENCES public.proveedor(id);


--
-- TOC entry 5358 (class 2606 OID 17800)
-- Name: cuenta_por_pagar cuenta_por_pagar_recepcion_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.cuenta_por_pagar
    ADD CONSTRAINT cuenta_por_pagar_recepcion_id_fkey FOREIGN KEY (recepcion_id) REFERENCES public.recepcion(id);


--
-- TOC entry 5359 (class 2606 OID 17829)
-- Name: detalle_nomina detalle_nomina_empleado_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_nomina
    ADD CONSTRAINT detalle_nomina_empleado_id_fkey FOREIGN KEY (empleado_id) REFERENCES public.empleado(id);


--
-- TOC entry 5360 (class 2606 OID 17824)
-- Name: detalle_nomina detalle_nomina_nomina_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_nomina
    ADD CONSTRAINT detalle_nomina_nomina_id_fkey FOREIGN KEY (nomina_id) REFERENCES public.nomina(id) ON DELETE CASCADE;


--
-- TOC entry 5332 (class 2606 OID 17472)
-- Name: detalle_oc detalle_oc_orden_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_oc
    ADD CONSTRAINT detalle_oc_orden_id_fkey FOREIGN KEY (orden_id) REFERENCES public.orden_compra(id) ON DELETE CASCADE;


--
-- TOC entry 5333 (class 2606 OID 17477)
-- Name: detalle_oc detalle_oc_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_oc
    ADD CONSTRAINT detalle_oc_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 5341 (class 2606 OID 17572)
-- Name: detalle_ov detalle_ov_orden_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_ov
    ADD CONSTRAINT detalle_ov_orden_id_fkey FOREIGN KEY (orden_id) REFERENCES public.orden_venta(id) ON DELETE CASCADE;


--
-- TOC entry 5342 (class 2606 OID 17577)
-- Name: detalle_ov detalle_ov_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_ov
    ADD CONSTRAINT detalle_ov_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 5353 (class 2606 OID 17761)
-- Name: detalle_recepcion detalle_recepcion_detalle_oc_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_recepcion
    ADD CONSTRAINT detalle_recepcion_detalle_oc_id_fkey FOREIGN KEY (detalle_oc_id) REFERENCES public.detalle_oc(id);


--
-- TOC entry 5354 (class 2606 OID 17766)
-- Name: detalle_recepcion detalle_recepcion_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_recepcion
    ADD CONSTRAINT detalle_recepcion_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 5355 (class 2606 OID 17756)
-- Name: detalle_recepcion detalle_recepcion_recepcion_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.detalle_recepcion
    ADD CONSTRAINT detalle_recepcion_recepcion_id_fkey FOREIGN KEY (recepcion_id) REFERENCES public.recepcion(id) ON DELETE CASCADE;


--
-- TOC entry 5331 (class 2606 OID 17449)
-- Name: empleado empleado_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.empleado
    ADD CONSTRAINT empleado_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5315 (class 2606 OID 17188)
-- Name: envio_notificacion envio_notificacion_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.envio_notificacion
    ADD CONSTRAINT envio_notificacion_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5318 (class 2606 OID 17260)
-- Name: existencia existencia_almacen_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.existencia
    ADD CONSTRAINT existencia_almacen_id_fkey FOREIGN KEY (almacen_id) REFERENCES public.almacen(id);


--
-- TOC entry 5319 (class 2606 OID 17255)
-- Name: existencia existencia_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.existencia
    ADD CONSTRAINT existencia_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 5343 (class 2606 OID 17611)
-- Name: factura factura_cliente_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.factura
    ADD CONSTRAINT factura_cliente_id_fkey FOREIGN KEY (cliente_id) REFERENCES public.cliente(id);


--
-- TOC entry 5344 (class 2606 OID 17606)
-- Name: factura factura_orden_venta_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.factura
    ADD CONSTRAINT factura_orden_venta_id_fkey FOREIGN KEY (orden_venta_id) REFERENCES public.orden_venta(id);


--
-- TOC entry 5320 (class 2606 OID 17289)
-- Name: movimiento_inventario movimiento_inventario_almacen_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_inventario
    ADD CONSTRAINT movimiento_inventario_almacen_id_fkey FOREIGN KEY (almacen_id) REFERENCES public.almacen(id);


--
-- TOC entry 5321 (class 2606 OID 17284)
-- Name: movimiento_inventario movimiento_inventario_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_inventario
    ADD CONSTRAINT movimiento_inventario_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 5322 (class 2606 OID 17294)
-- Name: movimiento_inventario movimiento_inventario_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_inventario
    ADD CONSTRAINT movimiento_inventario_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5345 (class 2606 OID 17635)
-- Name: movimiento_poliza movimiento_poliza_cuenta_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_poliza
    ADD CONSTRAINT movimiento_poliza_cuenta_id_fkey FOREIGN KEY (cuenta_id) REFERENCES public.cuenta_contable(id);


--
-- TOC entry 5346 (class 2606 OID 17630)
-- Name: movimiento_poliza movimiento_poliza_poliza_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.movimiento_poliza
    ADD CONSTRAINT movimiento_poliza_poliza_id_fkey FOREIGN KEY (poliza_id) REFERENCES public.poliza(id) ON DELETE CASCADE;


--
-- TOC entry 5352 (class 2606 OID 17737)
-- Name: nomina nomina_poliza_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.nomina
    ADD CONSTRAINT nomina_poliza_id_fkey FOREIGN KEY (poliza_id) REFERENCES public.poliza(id);


--
-- TOC entry 5314 (class 2606 OID 17160)
-- Name: notificacion notificacion_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.notificacion
    ADD CONSTRAINT notificacion_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5323 (class 2606 OID 17331)
-- Name: orden_compra orden_compra_almacen_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra
    ADD CONSTRAINT orden_compra_almacen_id_fkey FOREIGN KEY (almacen_id) REFERENCES public.almacen(id);


--
-- TOC entry 5324 (class 2606 OID 17341)
-- Name: orden_compra orden_compra_aprobado_por_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra
    ADD CONSTRAINT orden_compra_aprobado_por_fkey FOREIGN KEY (aprobado_por) REFERENCES public.usuario(id);


--
-- TOC entry 5325 (class 2606 OID 17336)
-- Name: orden_compra orden_compra_creado_por_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra
    ADD CONSTRAINT orden_compra_creado_por_fkey FOREIGN KEY (creado_por) REFERENCES public.usuario(id);


--
-- TOC entry 5326 (class 2606 OID 17326)
-- Name: orden_compra orden_compra_proveedor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_compra
    ADD CONSTRAINT orden_compra_proveedor_id_fkey FOREIGN KEY (proveedor_id) REFERENCES public.proveedor(id);


--
-- TOC entry 5327 (class 2606 OID 17380)
-- Name: orden_venta orden_venta_almacen_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta
    ADD CONSTRAINT orden_venta_almacen_id_fkey FOREIGN KEY (almacen_id) REFERENCES public.almacen(id);


--
-- TOC entry 5328 (class 2606 OID 17375)
-- Name: orden_venta orden_venta_cliente_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta
    ADD CONSTRAINT orden_venta_cliente_id_fkey FOREIGN KEY (cliente_id) REFERENCES public.cliente(id);


--
-- TOC entry 5329 (class 2606 OID 17385)
-- Name: orden_venta orden_venta_vendedor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.orden_venta
    ADD CONSTRAINT orden_venta_vendedor_id_fkey FOREIGN KEY (vendedor_id) REFERENCES public.usuario(id);


--
-- TOC entry 5361 (class 2606 OID 17859)
-- Name: pago pago_cuenta_por_cobrar_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_cuenta_por_cobrar_id_fkey FOREIGN KEY (cuenta_por_cobrar_id) REFERENCES public.cuenta_por_cobrar(id);


--
-- TOC entry 5362 (class 2606 OID 17854)
-- Name: pago pago_cuenta_por_pagar_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_cuenta_por_pagar_id_fkey FOREIGN KEY (cuenta_por_pagar_id) REFERENCES public.cuenta_por_pagar(id);


--
-- TOC entry 5363 (class 2606 OID 17864)
-- Name: pago pago_poliza_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_poliza_id_fkey FOREIGN KEY (poliza_id) REFERENCES public.poliza(id);


--
-- TOC entry 5364 (class 2606 OID 17869)
-- Name: pago pago_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5330 (class 2606 OID 17411)
-- Name: poliza poliza_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.poliza
    ADD CONSTRAINT poliza_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5312 (class 2606 OID 17116)
-- Name: producto producto_proveedor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.producto
    ADD CONSTRAINT producto_proveedor_id_fkey FOREIGN KEY (proveedor_id) REFERENCES public.proveedor(id);


--
-- TOC entry 5338 (class 2606 OID 17544)
-- Name: recepcion recepcion_almacen_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.recepcion
    ADD CONSTRAINT recepcion_almacen_id_fkey FOREIGN KEY (almacen_id) REFERENCES public.almacen(id);


--
-- TOC entry 5339 (class 2606 OID 17539)
-- Name: recepcion recepcion_orden_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.recepcion
    ADD CONSTRAINT recepcion_orden_id_fkey FOREIGN KEY (orden_id) REFERENCES public.orden_compra(id);


--
-- TOC entry 5340 (class 2606 OID 17549)
-- Name: recepcion recepcion_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.recepcion
    ADD CONSTRAINT recepcion_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5317 (class 2606 OID 17234)
-- Name: reporte_programado reporte_programado_creado_por_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.reporte_programado
    ADD CONSTRAINT reporte_programado_creado_por_fkey FOREIGN KEY (creado_por) REFERENCES public.usuario(id);


--
-- TOC entry 5334 (class 2606 OID 17511)
-- Name: requisicion requisicion_orden_compra_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion
    ADD CONSTRAINT requisicion_orden_compra_id_fkey FOREIGN KEY (orden_compra_id) REFERENCES public.orden_compra(id);


--
-- TOC entry 5335 (class 2606 OID 17506)
-- Name: requisicion requisicion_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion
    ADD CONSTRAINT requisicion_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 5336 (class 2606 OID 17516)
-- Name: requisicion requisicion_resuelto_por_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion
    ADD CONSTRAINT requisicion_resuelto_por_fkey FOREIGN KEY (resuelto_por) REFERENCES public.usuario(id);


--
-- TOC entry 5337 (class 2606 OID 17501)
-- Name: requisicion requisicion_solicitante_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.requisicion
    ADD CONSTRAINT requisicion_solicitante_id_fkey FOREIGN KEY (solicitante_id) REFERENCES public.usuario(id);


--
-- TOC entry 5309 (class 2606 OID 17053)
-- Name: rol_permiso rol_permiso_permiso_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.rol_permiso
    ADD CONSTRAINT rol_permiso_permiso_id_fkey FOREIGN KEY (permiso_id) REFERENCES public.permiso(id) ON DELETE CASCADE;


--
-- TOC entry 5310 (class 2606 OID 17048)
-- Name: rol_permiso rol_permiso_rol_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.rol_permiso
    ADD CONSTRAINT rol_permiso_rol_id_fkey FOREIGN KEY (rol_id) REFERENCES public.rol(id) ON DELETE CASCADE;


--
-- TOC entry 5313 (class 2606 OID 17137)
-- Name: sesion sesion_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.sesion
    ADD CONSTRAINT sesion_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 5350 (class 2606 OID 17707)
-- Name: solicitud_vacaciones solicitud_vacaciones_empleado_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.solicitud_vacaciones
    ADD CONSTRAINT solicitud_vacaciones_empleado_id_fkey FOREIGN KEY (empleado_id) REFERENCES public.empleado(id);


--
-- TOC entry 5351 (class 2606 OID 17712)
-- Name: solicitud_vacaciones solicitud_vacaciones_resuelto_por_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.solicitud_vacaciones
    ADD CONSTRAINT solicitud_vacaciones_resuelto_por_fkey FOREIGN KEY (resuelto_por) REFERENCES public.usuario(id);


--
-- TOC entry 5311 (class 2606 OID 17084)
-- Name: usuario usuario_rol_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: techsupply
--

ALTER TABLE ONLY public.usuario
    ADD CONSTRAINT usuario_rol_id_fkey FOREIGN KEY (rol_id) REFERENCES public.rol(id);


-- Completed on 2026-12-16 00:35:45

--
-- PostgreSQL database dump complete
--

\unrestrict icY2cWjhZghbnXpLppX4rPX6yP7JPavPIJFVoJLhixfg13vHt65srPIXwWQE5LC

