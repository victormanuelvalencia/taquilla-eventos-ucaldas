export type EstadoEvento = "borrador" | "publicado" | "cancelado";

export interface OrganizadorDto {
  id: string;
  nombre: string;
  correo: string;
}

export interface LocalidadDto {
  id: string;
  evento_id: string;
  nombre: string;
  aforo: number;
  precio_cop: number;
}

export interface EventoDto {
  id: string;
  organizador_id: string;
  nombre: string;
  fecha_hora_inicio: string;
  lugar: string;
  estado: EstadoEvento;
  localidades: LocalidadDto[];
}

export interface EventoCanceladoDto {
  evento: EventoDto;
  reservas_anuladas: number;
  reembolsos_exitosos: number;
  reembolsos_fallidos: number;
  notificaciones_enviadas: number;
  notificaciones_fallidas: number;
  advertencias: string[];
}

export interface LocalidadPeticion {
  nombre: string;
  aforo: number;
  precio_cop: number;
}

export interface RegistrarEventoPeticion {
  nombre: string;
  fecha_hora_inicio: string;
  lugar: string;
  localidades?: LocalidadPeticion[];
}

export interface EditarEventoBorradorPeticion {
  nombre: string;
  fecha_hora_inicio: string;
  lugar: string;
}

export interface DetalleCampoError {
  campo: string;
  mensaje: string;
}

export interface ErrorRespuestaHttp {
  codigo: string;
  detail: string;
  errores?: DetalleCampoError[];
}

interface OpcionesPeticion {
  metodo: "GET" | "POST" | "PUT" | "DELETE";
  ruta: string;
  organizadorId?: string;
  cuerpo?: unknown;
}

const URL_API_DEFECTO = "http://localhost:8000";
const PREFIJO_ORGANIZADOR = "/api/organizador";
const ENCABEZADO_ORGANIZADOR = "X-Organizador-Id";

const MENSAJES_POR_ESTADO: Readonly<Record<number, { codigo: string; mensaje: string }>> = {
  400: {
    codigo: "validacion_dominio",
    mensaje: "Los datos enviados incumplen una regla de negocio.",
  },
  403: {
    codigo: "evento_no_pertenece_a_organizador",
    mensaje: "El evento solicitado no pertenece al organizador seleccionado.",
  },
  404: {
    codigo: "recurso_no_encontrado",
    mensaje: "El organizador, evento o localidad solicitada no existe.",
  },
  409: {
    codigo: "conflicto_dominio",
    mensaje: "La operación entra en conflicto con el estado actual del evento o sus localidades.",
  },
  422: {
    codigo: "validacion_entrada",
    mensaje: "El formato o la estructura de los datos enviados no es válido.",
  },
};

export class ErrorApiOrganizador extends Error {
  readonly status: number;
  readonly codigo: string;
  readonly errores: readonly DetalleCampoError[];

  constructor(
    status: number,
    codigo: string,
    mensaje: string,
    errores: readonly DetalleCampoError[] = [],
  ) {
    super(mensaje);
    this.name = "ErrorApiOrganizador";
    this.status = status;
    this.codigo = codigo;
    this.errores = errores;
  }
}

export function esErrorApiOrganizador(error: unknown): error is ErrorApiOrganizador {
  return error instanceof ErrorApiOrganizador;
}

export function obtenerUrlBaseApi(): string {
  const urlConfigurada = import.meta.env.VITE_API_BASE_URL;
  const base = urlConfigurada === undefined ? URL_API_DEFECTO : urlConfigurada;
  return base.trim().replace(/\/+$/, "");
}

function esRegistro(valor: unknown): valor is Record<string, unknown> {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor);
}

function extraerDetallesCampo(cuerpo: Record<string, unknown>): DetalleCampoError[] {
  if (Array.isArray(cuerpo.errores)) {
    return cuerpo.errores
      .filter((item): item is Record<string, unknown> => esRegistro(item))
      .map((item) => ({
        campo: typeof item.campo === "string" && item.campo.trim() ? item.campo : "solicitud",
        mensaje:
          typeof item.mensaje === "string" && item.mensaje.trim()
            ? item.mensaje
            : "Valor inválido.",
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

function respaldoPorEstado(status: number): { codigo: string; mensaje: string } {
  const conocido = MENSAJES_POR_ESTADO[status];
  if (conocido) {
    return conocido;
  }
  if (status >= 500) {
    return {
      codigo: "error_servidor",
      mensaje: "Ocurrió un error interno en el servidor al procesar la solicitud.",
    };
  }
  return {
    codigo: "error_http",
    mensaje: `La solicitud no pudo completarse (código HTTP ${status}).`,
  };
}

export function normalizarErrorHttp(status: number, cuerpo: unknown): ErrorApiOrganizador {
  const respaldo = respaldoPorEstado(status);
  if (!esRegistro(cuerpo)) {
    return new ErrorApiOrganizador(status, respaldo.codigo, respaldo.mensaje);
  }

  const codigo =
    typeof cuerpo.codigo === "string" && cuerpo.codigo.trim() ? cuerpo.codigo.trim() : respaldo.codigo;
  const errores = extraerDetallesCampo(cuerpo);

  let mensaje = "";
  if (typeof cuerpo.detail === "string" && cuerpo.detail.trim()) {
    mensaje = cuerpo.detail.trim();
  } else if (errores.length > 0) {
    mensaje = errores.map((item) => item.mensaje).join("; ");
  } else if (typeof cuerpo.message === "string" && cuerpo.message.trim()) {
    mensaje = cuerpo.message.trim();
  } else {
    mensaje = respaldo.mensaje;
  }

  return new ErrorApiOrganizador(status, codigo, mensaje, errores);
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

export function crearClienteOrganizador(baseUrl: string = obtenerUrlBaseApi()) {
  const raiz = baseUrl.trim().replace(/\/+$/, "");

  async function solicitarJson<T>(opciones: OpcionesPeticion): Promise<T> {
    const headers: Record<string, string> = {
      Accept: "application/json",
    };
    if (opciones.organizadorId !== undefined) {
      headers[ENCABEZADO_ORGANIZADOR] = opciones.organizadorId;
    }
    if (opciones.cuerpo !== undefined) {
      headers["Content-Type"] = "application/json";
    }

    let respuesta: Response;
    try {
      respuesta = await fetch(`${raiz}${PREFIJO_ORGANIZADOR}${opciones.ruta}`, {
        method: opciones.metodo,
        headers,
        body: opciones.cuerpo !== undefined ? JSON.stringify(opciones.cuerpo) : undefined,
      });
    } catch {
      throw new ErrorApiOrganizador(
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
      throw new ErrorApiOrganizador(
        respuesta.status,
        "respuesta_invalida",
        "El servidor devolvió una respuesta inesperada sin contenido JSON válido.",
      );
    }
    return datos as T;
  }

  return {
    listarOrganizadores(): Promise<OrganizadorDto[]> {
      return solicitarJson<OrganizadorDto[]>({
        metodo: "GET",
        ruta: "/organizadores",
      });
    },

    registrarEvento(
      organizadorId: string,
      peticion: RegistrarEventoPeticion,
    ): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "POST",
        ruta: "/eventos",
        organizadorId,
        cuerpo: peticion,
      });
    },

    listarEventosPropios(organizadorId: string): Promise<EventoDto[]> {
      return solicitarJson<EventoDto[]>({
        metodo: "GET",
        ruta: "/eventos",
        organizadorId,
      });
    },

    consultarEventoPropio(organizadorId: string, eventoId: string): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "GET",
        ruta: `/eventos/${encodeURIComponent(eventoId)}`,
        organizadorId,
      });
    },

    editarEventoBorrador(
      organizadorId: string,
      eventoId: string,
      peticion: EditarEventoBorradorPeticion,
    ): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "PUT",
        ruta: `/eventos/${encodeURIComponent(eventoId)}`,
        organizadorId,
        cuerpo: peticion,
      });
    },

    publicarEvento(organizadorId: string, eventoId: string): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "POST",
        ruta: `/eventos/${encodeURIComponent(eventoId)}/publicar`,
        organizadorId,
      });
    },

    cancelarEvento(organizadorId: string, eventoId: string): Promise<EventoCanceladoDto> {
      return solicitarJson<EventoCanceladoDto>({
        metodo: "POST",
        ruta: `/eventos/${encodeURIComponent(eventoId)}/cancelar`,
        organizadorId,
      });
    },

    agregarLocalidad(
      organizadorId: string,
      eventoId: string,
      peticion: LocalidadPeticion,
    ): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "POST",
        ruta: `/eventos/${encodeURIComponent(eventoId)}/localidades`,
        organizadorId,
        cuerpo: peticion,
      });
    },

    actualizarLocalidad(
      organizadorId: string,
      eventoId: string,
      localidadId: string,
      peticion: LocalidadPeticion,
    ): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "PUT",
        ruta: `/eventos/${encodeURIComponent(eventoId)}/localidades/${encodeURIComponent(localidadId)}`,
        organizadorId,
        cuerpo: peticion,
      });
    },

    eliminarLocalidad(
      organizadorId: string,
      eventoId: string,
      localidadId: string,
    ): Promise<EventoDto> {
      return solicitarJson<EventoDto>({
        metodo: "DELETE",
        ruta: `/eventos/${encodeURIComponent(eventoId)}/localidades/${encodeURIComponent(localidadId)}`,
        organizadorId,
      });
    },
  };
}

export const clienteOrganizador = crearClienteOrganizador();

export const {
  listarOrganizadores,
  registrarEvento,
  listarEventosPropios,
  consultarEventoPropio,
  editarEventoBorrador,
  publicarEvento,
  cancelarEvento,
  agregarLocalidad,
  actualizarLocalidad,
  eliminarLocalidad,
} = clienteOrganizador;
