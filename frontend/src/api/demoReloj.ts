export interface EstadoRelojDemoDto {
  modo: string;
  fijado: boolean;
  fecha_hora_bogota: string;
  fecha_hora_utc: string;
}

export interface FijarRelojDemoPeticion {
  fecha_hora: string;
}

export interface AvanzarRelojDemoPeticion {
  minutos: number;
}

const URL_API_DEFECTO = "http://localhost:8000";
const PREFIJO_DEMO_RELOJ = "/api/demo/reloj";

export class ErrorApiDemoReloj extends Error {
  readonly status: number;
  readonly codigo: string;

  constructor(status: number, codigo: string, mensaje: string) {
    super(mensaje);
    this.name = "ErrorApiDemoReloj";
    this.status = status;
    this.codigo = codigo;
  }
}

export function esErrorApiDemoReloj(error: unknown): error is ErrorApiDemoReloj {
  return error instanceof ErrorApiDemoReloj;
}

function obtenerUrlBaseApi(): string {
  const urlConfigurada = import.meta.env.VITE_API_BASE_URL;
  const base = urlConfigurada === undefined ? URL_API_DEFECTO : urlConfigurada;
  return base.trim().replace(/\/+$/, "");
}

function esRegistro(valor: unknown): valor is Record<string, unknown> {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor);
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

function extraerMensajeError(status: number, cuerpo: unknown): { codigo: string; mensaje: string } {
  if (esRegistro(cuerpo)) {
    const codigo =
      typeof cuerpo.codigo === "string" && cuerpo.codigo.trim()
        ? cuerpo.codigo.trim()
        : "error_reloj_demo";
    const mensaje =
      typeof cuerpo.detail === "string" && cuerpo.detail.trim()
        ? cuerpo.detail.trim()
        : `No fue posible actualizar el reloj de demostración (HTTP ${status}).`;
    return { codigo, mensaje };
  }
  return {
    codigo: "error_reloj_demo",
    mensaje: `No fue posible actualizar el reloj de demostración (HTTP ${status}).`,
  };
}

export function crearClienteDemoReloj(baseUrl: string = obtenerUrlBaseApi()) {
  const raiz = baseUrl.trim().replace(/\/+$/, "");

  async function solicitarJson<T>(
    metodo: "GET" | "PUT" | "POST",
    ruta: string,
    cuerpo?: unknown,
  ): Promise<T> {
    const headers: Record<string, string> = {
      Accept: "application/json",
    };
    if (cuerpo !== undefined) {
      headers["Content-Type"] = "application/json";
    }

    let respuesta: Response;
    try {
      respuesta = await fetch(`${raiz}${PREFIJO_DEMO_RELOJ}${ruta}`, {
        method: metodo,
        headers,
        body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
      });
    } catch {
      throw new ErrorApiDemoReloj(
        0,
        "error_conexion",
        "No fue posible conectar con el endpoint de reloj de demostración.",
      );
    }

    const datos = await leerCuerpoSeguro(respuesta);
    if (!respuesta.ok) {
      const detalle = extraerMensajeError(respuesta.status, datos);
      throw new ErrorApiDemoReloj(respuesta.status, detalle.codigo, detalle.mensaje);
    }
    if (datos === null) {
      throw new ErrorApiDemoReloj(
        respuesta.status,
        "respuesta_invalida",
        "El servidor devolvió una respuesta vacía para el reloj de demostración.",
      );
    }
    return datos as T;
  }

  return {
    async consultarEstado(): Promise<EstadoRelojDemoDto | null> {
      try {
        const respuesta = await fetch(`${raiz}${PREFIJO_DEMO_RELOJ}`, {
          method: "GET",
          headers: { Accept: "application/json" },
        });
        if (respuesta.status === 404 || respuesta.status === 405) {
          return null;
        }
        const datos = await leerCuerpoSeguro(respuesta);
        if (!respuesta.ok || datos === null) {
          return null;
        }
        return datos as EstadoRelojDemoDto;
      } catch {
        return null;
      }
    },

    fijar(peticion: FijarRelojDemoPeticion): Promise<EstadoRelojDemoDto> {
      return solicitarJson<EstadoRelojDemoDto>("PUT", "", peticion);
    },

    avanzarMinutos(peticion: AvanzarRelojDemoPeticion): Promise<EstadoRelojDemoDto> {
      return solicitarJson<EstadoRelojDemoDto>("POST", "/avanzar", peticion);
    },

    restablecer(): Promise<EstadoRelojDemoDto> {
      return solicitarJson<EstadoRelojDemoDto>("POST", "/restablecer");
    },
  };
}

export const clienteDemoReloj = crearClienteDemoReloj();
