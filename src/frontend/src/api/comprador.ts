export interface LocalidadPublicaDto {
  id: string;
  nombre: string;
  precio_cop: number;
  cupo_disponible: number;
}

export interface EventoCarteleraDto {
  id: string;
  nombre: string;
  fecha_hora_inicio: string;
  fecha: string;
  hora_inicio: string;
  lugar: string;
  localidades: LocalidadPublicaDto[];
}

export interface FiltrosCartelera {
  busqueda?: string;
  fecha?: string;
}

export type EstadoReserva = "vigente" | "confirmada" | "vencida" | "anulada";

export type EstadoPago = "pendiente" | "rechazado" | "aprobado" | "reembolsado";

export type FormatoCodigoQr = "SVG" | "PNG";

export interface DescriptorFormatoCodigoQr {
  readonly formato: FormatoCodigoQr;
  readonly mimeType: "image/svg+xml" | "image/png";
  readonly extensionArchivo: "svg" | "png";
}

export interface BoletaEmitidaDto {
  id: string;
  codigo: string;
  evento_id: string;
  localidad_id: string;
  reserva_id: string;
  pago_id?: string | null;
  comprador_documento: string;
  precio_pagado_cop: number;
  tiene_descuento_sia: boolean;
  codigo_qr_contenido: string;
  codigo_qr_imagen_base64: string;
  codigo_qr_formato: FormatoCodigoQr | (string & {});
  emitida_en: string;
}

export function resolverFormatoCodigoQr(
  formatoCrudo?: string | null,
): DescriptorFormatoCodigoQr {
  const normalizado = formatoCrudo?.trim().toUpperCase();
  if (normalizado === "PNG") {
    return {
      formato: "PNG",
      mimeType: "image/png",
      extensionArchivo: "png",
    };
  }
  return {
    formato: "SVG",
    mimeType: "image/svg+xml",
    extensionArchivo: "svg",
  };
}

export interface ResultadoProcesoPagoDto {
  reserva_id: string;
  reserva_estado: EstadoReserva;
  expira_en: string;
  monto_total_cop: number;
  pago_id?: string | null;
  pago_estado?: EstadoPago | null;
  proveedor_pasarela?: string | null;
  referencia_externa?: string | null;
  mensaje: string;
  boletas_emitidas: BoletaEmitidaDto[];
  advertencia_emision?: string | null;
}

export type AccionConfirmacionTardia = "confirmada" | "reembolsada" | "idempotente";

export interface ConfirmacionTardiaPeticion {
  proveedor_pasarela: string;
  referencia_externa: string;
}

export interface ConfirmacionTardiaResultadoDto {
  accion: AccionConfirmacionTardia;
  pago_estado: EstadoPago;
  reserva_estado: EstadoReserva;
  motivo?: string | null;
  boletas_emitidas: BoletaEmitidaDto[];
  advertencia?: string | null;
}

export interface CrearReservaPeticion {
  evento_id: string;
  localidad_id: string;
  cantidad: number;
  documento: string;
  correo: string;
  celular: string;
}

export interface ReservaCreadaDto {
  id: string;
  evento_id: string;
  evento_nombre: string;
  localidad_id: string;
  localidad_nombre: string;
  comprador_documento: string;
  cantidad: number;
  monto_total_cop: number;
  aplico_descuento_sia: boolean;
  porcentaje_descuento_sia: number;
  advertencia_sia?: string | null;
  estado: EstadoReserva;
  creada_en: string;
  expira_en: string;
}

export interface DetalleCampoErrorComprador {
  campo: string;
  mensaje: string;
}

interface OpcionesPeticionComprador {
  metodo: "GET" | "POST";
  ruta: string;
  prefijo?: string;
  cuerpo?: unknown;
  forzarMensajeCarteleraEn404?: boolean;
}

const URL_API_DEFECTO = "http://localhost:8000";
const PREFIJO_COMPRADOR = "/api/comprador";
const PREFIJO_PAGOS = "/api/pagos";
const MENSAJE_EVENTO_NO_DISPONIBLE = "El evento no está disponible en la cartelera pública.";

export class ErrorApiComprador extends Error {
  readonly status: number;
  readonly codigo: string;
  readonly errores: readonly DetalleCampoErrorComprador[];

  constructor(
    status: number,
    codigo: string,
    mensaje: string,
    errores: readonly DetalleCampoErrorComprador[] = [],
  ) {
    super(mensaje);
    this.name = "ErrorApiComprador";
    this.status = status;
    this.codigo = codigo;
    this.errores = errores;
  }
}

export function esErrorApiComprador(error: unknown): error is ErrorApiComprador {
  return error instanceof ErrorApiComprador;
}

function obtenerUrlBaseApi(): string {
  const urlConfigurada = import.meta.env.VITE_API_BASE_URL;
  const base = urlConfigurada === undefined ? URL_API_DEFECTO : urlConfigurada;
  return base.trim().replace(/\/+$/, "");
}

function esRegistro(valor: unknown): valor is Record<string, unknown> {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor);
}

function extraerDetallesCampo(cuerpo: Record<string, unknown>): DetalleCampoErrorComprador[] {
  if (Array.isArray(cuerpo.errores)) {
    return cuerpo.errores
      .filter((item): item is Record<string, unknown> => esRegistro(item))
      .map((item) => ({
        campo: typeof item.campo === "string" && item.campo.trim() ? item.campo : "solicitud",
        mensaje:
          typeof item.mensaje === "string" && item.mensaje.trim() ? item.mensaje : "Valor inválido.",
      }));
  }

  if (Array.isArray(cuerpo.detail)) {
    return cuerpo.detail
      .filter((item): item is Record<string, unknown> => esRegistro(item))
      .map((item) => {
        const ruta = Array.isArray(item.loc)
          ? item.loc
              .filter((segmento) => segmento !== "body")
              .map((segmento) => String(segmento))
              .join(".")
          : "";
        return {
          campo: ruta || "solicitud",
          mensaje: typeof item.msg === "string" && item.msg.trim() ? item.msg : "Valor inválido.",
        };
      });
  }

  return [];
}

function respaldoPorEstado(
  status: number,
  forzarMensajeCarteleraEn404: boolean,
): { codigo: string; mensaje: string } {
  if (status === 404) {
    if (forzarMensajeCarteleraEn404) {
      return {
        codigo: "evento_no_disponible_en_cartelera",
        mensaje: MENSAJE_EVENTO_NO_DISPONIBLE,
      };
    }
    return {
      codigo: "recurso_no_encontrado",
      mensaje: "El evento o la localidad seleccionada no está disponible para reservar.",
    };
  }
  if (status === 400) {
    return {
      codigo: "validacion_dominio",
      mensaje: "Los datos enviados incumplen una regla de negocio.",
    };
  }
  if (status === 409) {
    return {
      codigo: "conflicto_dominio",
      mensaje:
        "No fue posible completar la reserva por un conflicto con la disponibilidad o el estado del evento.",
    };
  }
  if (status === 422) {
    return {
      codigo: "validacion_entrada",
      mensaje: "El formato o la estructura de los datos enviados no es válido.",
    };
  }
  if (status === 503) {
    return {
      codigo: "error_compensacion_reembolso",
      mensaje:
        "No fue posible completar el reembolso automático en la pasarela; el intento quedó registrado en la bitácora de compensación.",
    };
  }
  if (status >= 500) {
    return {
      codigo: "error_servidor",
      mensaje: "Ocurrió un error interno en el servidor al procesar la solicitud.",
    };
  }
  return {
    codigo: "error_http",
    mensaje: `No fue posible completar la solicitud (código HTTP ${status}).`,
  };
}

function normalizarErrorHttp(
  status: number,
  cuerpo: unknown,
  forzarMensajeCarteleraEn404 = false,
): ErrorApiComprador {
  const respaldo = respaldoPorEstado(status, forzarMensajeCarteleraEn404);
  if (status === 404 && forzarMensajeCarteleraEn404) {
    return new ErrorApiComprador(404, respaldo.codigo, MENSAJE_EVENTO_NO_DISPONIBLE);
  }
  if (!esRegistro(cuerpo)) {
    return new ErrorApiComprador(status, respaldo.codigo, respaldo.mensaje);
  }

  const codigo =
    typeof cuerpo.codigo === "string" && cuerpo.codigo.trim() ? cuerpo.codigo.trim() : respaldo.codigo;
  const errores = extraerDetallesCampo(cuerpo);
  const mensaje =
    typeof cuerpo.detail === "string" && cuerpo.detail.trim()
      ? cuerpo.detail.trim()
      : errores.length > 0
        ? errores.map((item) => item.mensaje).join("; ")
        : typeof cuerpo.message === "string" && cuerpo.message.trim()
          ? cuerpo.message.trim()
          : respaldo.mensaje;

  return new ErrorApiComprador(status, codigo, mensaje, errores);
}

async function leerCuerpoSeguro(respuesta: Response): Promise<unknown> {
  const texto = await respuesta.text();
  if (!texto.trim()) {
    return null;
  }
  try {
    return JSON.parse(texto) as unknown;
  } catch {
    return null;
  }
}

export function crearClienteComprador(baseUrl: string = obtenerUrlBaseApi()) {
  const raiz = baseUrl.trim().replace(/\/+$/, "");

  async function solicitarJson<T>(opciones: OpcionesPeticionComprador): Promise<T> {
    const headers: Record<string, string> = {
      Accept: "application/json",
    };
    if (opciones.cuerpo !== undefined) {
      headers["Content-Type"] = "application/json";
    }

    const prefijo = opciones.prefijo ?? PREFIJO_COMPRADOR;
    let respuesta: Response;
    try {
      respuesta = await fetch(`${raiz}${prefijo}${opciones.ruta}`, {
        method: opciones.metodo,
        headers,
        body: opciones.cuerpo !== undefined ? JSON.stringify(opciones.cuerpo) : undefined,
      });
    } catch {
      throw new ErrorApiComprador(
        0,
        "error_conexion",
        "No fue posible conectar con el servidor de Taquilla Eventos UCaldas.",
      );
    }

    const datos = await leerCuerpoSeguro(respuesta);
    if (!respuesta.ok) {
      throw normalizarErrorHttp(
        respuesta.status,
        datos,
        opciones.forzarMensajeCarteleraEn404 ?? false,
      );
    }
    if (datos === null) {
      throw new ErrorApiComprador(
        respuesta.status,
        "respuesta_invalida",
        "El servidor devolvió una respuesta inesperada sin contenido JSON válido.",
      );
    }
    return datos as T;
  }

  return {
    listarCartelera(filtros: FiltrosCartelera = {}): Promise<EventoCarteleraDto[]> {
      const parametros = new URLSearchParams();
      const busqueda = filtros.busqueda?.trim() ?? "";
      const fecha = filtros.fecha?.trim() ?? "";
      if (busqueda) {
        parametros.set("busqueda", busqueda);
      }
      if (fecha) {
        parametros.set("fecha", fecha);
      }
      const query = parametros.toString();
      const ruta = query ? `/cartelera?${query}` : "/cartelera";
      return solicitarJson<EventoCarteleraDto[]>({
        metodo: "GET",
        ruta,
      });
    },

    consultarEventoCartelera(eventoId: string): Promise<EventoCarteleraDto> {
      return solicitarJson<EventoCarteleraDto>({
        metodo: "GET",
        ruta: `/cartelera/${encodeURIComponent(eventoId)}`,
        forzarMensajeCarteleraEn404: true,
      });
    },

    crearReserva(peticion: CrearReservaPeticion): Promise<ReservaCreadaDto> {
      return solicitarJson<ReservaCreadaDto>({
        metodo: "POST",
        ruta: "/reservas",
        cuerpo: peticion,
      });
    },

    procesarPagoReserva(reservaId: string): Promise<ResultadoProcesoPagoDto> {
      return solicitarJson<ResultadoProcesoPagoDto>({
        metodo: "POST",
        ruta: `/reservas/${encodeURIComponent(reservaId)}/pagos`,
      });
    },

    consultarEstadoPagoReserva(reservaId: string): Promise<ResultadoProcesoPagoDto> {
      return solicitarJson<ResultadoProcesoPagoDto>({
        metodo: "POST",
        ruta: `/reservas/${encodeURIComponent(reservaId)}/pagos/consultar`,
      });
    },

    procesarConfirmacionTardia(
      peticion: ConfirmacionTardiaPeticion,
    ): Promise<ConfirmacionTardiaResultadoDto> {
      return solicitarJson<ConfirmacionTardiaResultadoDto>({
        metodo: "POST",
        prefijo: PREFIJO_PAGOS,
        ruta: "/confirmacion-tardia",
        cuerpo: peticion,
      });
    },
  };
}

export const clienteComprador = crearClienteComprador();

export const {
  listarCartelera,
  consultarEventoCartelera,
  crearReserva,
  procesarPagoReserva,
  consultarEstadoPagoReserva,
  procesarConfirmacionTardia,
} = clienteComprador;
