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

export interface DetalleCampoErrorComprador {
  campo: string;
  mensaje: string;
}

const URL_API_DEFECTO = "http://localhost:8000";
const PREFIJO_COMPRADOR = "/api/comprador";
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
  if (!Array.isArray(cuerpo.errores)) {
    return [];
  }
  return cuerpo.errores
    .filter((item): item is Record<string, unknown> => esRegistro(item))
    .map((item) => ({
      campo: typeof item.campo === "string" && item.campo.trim() ? item.campo : "solicitud",
      mensaje:
        typeof item.mensaje === "string" && item.mensaje.trim() ? item.mensaje : "Valor inválido.",
    }));
}

function respaldoPorEstado(status: number): { codigo: string; mensaje: string } {
  if (status === 404) {
    return {
      codigo: "evento_no_disponible_en_cartelera",
      mensaje: MENSAJE_EVENTO_NO_DISPONIBLE,
    };
  }
  if (status === 400) {
    return {
      codigo: "validacion_dominio",
      mensaje: "Los parámetros de búsqueda no son válidos.",
    };
  }
  if (status === 422) {
    return {
      codigo: "validacion_entrada",
      mensaje: "El formato de los parámetros de consulta no es válido.",
    };
  }
  if (status >= 500) {
    return {
      codigo: "error_servidor",
      mensaje: "Ocurrió un error interno en el servidor al consultar la cartelera.",
    };
  }
  return {
    codigo: "error_http",
    mensaje: `No fue posible completar la consulta (código HTTP ${status}).`,
  };
}

function normalizarErrorHttp(status: number, cuerpo: unknown): ErrorApiComprador {
  const respaldo = respaldoPorEstado(status);
  if (status === 404) {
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

  async function solicitarGetJson<T>(ruta: string): Promise<T> {
    let respuesta: Response;
    try {
      respuesta = await fetch(`${raiz}${PREFIJO_COMPRADOR}${ruta}`, {
        method: "GET",
        headers: {
          Accept: "application/json",
        },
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
      throw normalizarErrorHttp(respuesta.status, datos);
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
      return solicitarGetJson<EventoCarteleraDto[]>(ruta);
    },

    consultarEventoCartelera(eventoId: string): Promise<EventoCarteleraDto> {
      return solicitarGetJson<EventoCarteleraDto>(`/cartelera/${encodeURIComponent(eventoId)}`);
    },
  };
}

export const clienteComprador = crearClienteComprador();

export const { listarCartelera, consultarEventoCartelera } = clienteComprador;
