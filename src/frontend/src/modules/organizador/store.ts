import { defineStore } from "pinia";
import { computed, ref } from "vue";

import {
  clienteOrganizador,
  esErrorApiOrganizador,
  type DetalleCampoError,
  type EditarEventoBorradorPeticion,
  type EstadoEvento,
  type EventoCanceladoDto,
  type EventoDto,
  type LocalidadPeticion,
  type OrganizadorDto,
  type RegistrarEventoPeticion,
} from "../../api/organizador";

const CLAVE_ORGANIZADOR_SESION = "taquilla_ucaldas_organizador_id";
const ZONA_HORARIA_BOGOTA = "America/Bogota";

const ETIQUETAS_ESTADO: Readonly<Record<EstadoEvento, string>> = {
  borrador: "Borrador",
  publicado: "Publicado",
  cancelado: "Cancelado",
};

function leerOrganizadorGuardado(): string {
  try {
    return window.sessionStorage.getItem(CLAVE_ORGANIZADOR_SESION) ?? "";
  } catch {
    return "";
  }
}

function guardarOrganizadorEnSesion(organizadorId: string): void {
  try {
    if (organizadorId) {
      window.sessionStorage.setItem(CLAVE_ORGANIZADOR_SESION, organizadorId);
    } else {
      window.sessionStorage.removeItem(CLAVE_ORGANIZADOR_SESION);
    }
  } catch {
    // Ignorar errores de almacenamiento en entornos restringidos.
  }
}

export function etiquetaEstadoEvento(estado: EstadoEvento): string {
  return ETIQUETAS_ESTADO[estado];
}

export function formatearPrecioCop(precioCop: number): string {
  const formato = new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(precioCop);
  return precioCop === 0 ? `${formato} (Gratuito)` : formato;
}

export function formatearFechaHoraBogota(fechaHoraIso: string): string {
  const fecha = new Date(fechaHoraIso);
  if (Number.isNaN(fecha.getTime())) {
    return fechaHoraIso;
  }
  return new Intl.DateTimeFormat("es-CO", {
    timeZone: ZONA_HORARIA_BOGOTA,
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(fecha);
}

export function extraerFechaYHoraBogota(fechaHoraIso: string): { fecha: string; hora: string } {
  const fecha = new Date(fechaHoraIso);
  if (Number.isNaN(fecha.getTime())) {
    return { fecha: "", hora: "" };
  }

  const partes = new Intl.DateTimeFormat("en-CA", {
    timeZone: ZONA_HORARIA_BOGOTA,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(fecha);

  const obtenerParte = (tipo: Intl.DateTimeFormatPartTypes): string =>
    partes.find((parte) => parte.type === tipo)?.value ?? "";

  const anio = obtenerParte("year");
  const mes = obtenerParte("month");
  const dia = obtenerParte("day");
  const hora = obtenerParte("hour");
  const minuto = obtenerParte("minute");

  if (!anio || !mes || !dia || !hora || !minuto) {
    return { fecha: "", hora: "" };
  }

  return {
    fecha: `${anio}-${mes}-${dia}`,
    hora: `${hora}:${minuto}`,
  };
}

export function construirFechaHoraBogotaIso(fecha: string, hora: string): string {
  return `${fecha.trim()}T${hora.trim()}:00`;
}

export const useOrganizadorStore = defineStore("organizador", () => {
  const organizadores = ref<OrganizadorDto[]>([]);
  const organizadorSeleccionadoId = ref<string>(leerOrganizadorGuardado());
  const eventos = ref<EventoDto[]>([]);
  const eventoActual = ref<EventoDto | null>(null);

  const cargandoOrganizadores = ref(false);
  const cargandoEventos = ref(false);
  const cargandoDetalle = ref(false);
  const procesando = ref(false);
  const publicandoEventoId = ref<string | null>(null);
  const cancelandoEventoId = ref<string | null>(null);
  const ultimaCancelacion = ref<EventoCanceladoDto | null>(null);

  const error = ref<string | null>(null);
  const erroresCampos = ref<DetalleCampoError[]>([]);
  const mensajeExito = ref<string | null>(null);

  const organizadorActual = computed<OrganizadorDto | null>(
    () => organizadores.value.find((item) => item.id === organizadorSeleccionadoId.value) ?? null,
  );

  const hayOrganizadorSeleccionado = computed<boolean>(
    () => organizadorSeleccionadoId.value.trim().length > 0,
  );

  const eventoActualEsBorrador = computed<boolean>(
    () => eventoActual.value?.estado === "borrador",
  );

  const eventoActualEsCancelable = computed<boolean>(
    () => eventoActual.value !== null && eventoActual.value.estado !== "cancelado",
  );

  function limpiarMensajes(): void {
    error.value = null;
    erroresCampos.value = [];
    mensajeExito.value = null;
  }

  function limpiarResumenCancelacion(): void {
    ultimaCancelacion.value = null;
  }

  function registrarError(causa: unknown): void {
    mensajeExito.value = null;
    if (esErrorApiOrganizador(causa)) {
      error.value = causa.message;
      erroresCampos.value = [...causa.errores];
      return;
    }
    error.value =
      causa instanceof Error && causa.message.trim()
        ? causa.message
        : "Ocurrió un error inesperado al comunicarse con el servidor.";
    erroresCampos.value = [];
  }

  function sincronizarEventoEnLista(actualizado: EventoDto): void {
    const indice = eventos.value.findIndex((item) => item.id === actualizado.id);
    if (indice >= 0) {
      eventos.value.splice(indice, 1, actualizado);
    } else {
      eventos.value.unshift(actualizado);
    }
  }

  function requerirOrganizadorSeleccionado(): string {
    const id = organizadorSeleccionadoId.value.trim();
    if (!id) {
      throw new Error("Debes seleccionar un perfil de organizador registrado.");
    }
    return id;
  }

  async function cargarOrganizadores(): Promise<void> {
    cargandoOrganizadores.value = true;
    error.value = null;
    erroresCampos.value = [];

    try {
      const lista = await clienteOrganizador.listarOrganizadores();
      organizadores.value = lista;

      if (
        organizadorSeleccionadoId.value &&
        !lista.some((item) => item.id === organizadorSeleccionadoId.value)
      ) {
        organizadorSeleccionadoId.value = "";
        guardarOrganizadorEnSesion("");
        eventos.value = [];
        eventoActual.value = null;
        ultimaCancelacion.value = null;
      }
    } catch (causa) {
      registrarError(causa);
    } finally {
      cargandoOrganizadores.value = false;
    }
  }

  async function seleccionarOrganizador(organizadorId: string): Promise<void> {
    limpiarMensajes();
    limpiarResumenCancelacion();
    organizadorSeleccionadoId.value = organizadorId;
    guardarOrganizadorEnSesion(organizadorId);
    eventoActual.value = null;

    if (!organizadorId) {
      eventos.value = [];
      return;
    }
    await cargarEventosPropios();
  }

  async function cargarEventosPropios(): Promise<void> {
    if (!organizadorSeleccionadoId.value.trim()) {
      eventos.value = [];
      return;
    }

    cargandoEventos.value = true;
    error.value = null;
    erroresCampos.value = [];

    try {
      eventos.value = await clienteOrganizador.listarEventosPropios(
        organizadorSeleccionadoId.value,
      );
    } catch (causa) {
      eventos.value = [];
      registrarError(causa);
    } finally {
      cargandoEventos.value = false;
    }
  }

  async function registrarEvento(peticion: RegistrarEventoPeticion): Promise<EventoDto | null> {
    limpiarMensajes();
    limpiarResumenCancelacion();
    procesando.value = true;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const creado = await clienteOrganizador.registrarEvento(organizadorId, peticion);
      sincronizarEventoEnLista(creado);
      mensajeExito.value = `Evento "${creado.nombre}" registrado en estado borrador.`;
      return creado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
    }
  }

  async function consultarEventoDetalle(eventoId: string): Promise<EventoDto | null> {
    cargandoDetalle.value = true;
    eventoActual.value = null;
    if (ultimaCancelacion.value?.evento.id !== eventoId) {
      ultimaCancelacion.value = null;
    }
    error.value = null;
    erroresCampos.value = [];

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const detalle = await clienteOrganizador.consultarEventoPropio(organizadorId, eventoId);
      eventoActual.value = detalle;
      sincronizarEventoEnLista(detalle);
      return detalle;
    } catch (causa) {
      eventoActual.value = null;
      registrarError(causa);
      return null;
    } finally {
      cargandoDetalle.value = false;
    }
  }

  async function editarEventoBorrador(
    eventoId: string,
    peticion: EditarEventoBorradorPeticion,
  ): Promise<EventoDto | null> {
    limpiarMensajes();
    procesando.value = true;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const actualizado = await clienteOrganizador.editarEventoBorrador(
        organizadorId,
        eventoId,
        peticion,
      );
      eventoActual.value = actualizado;
      sincronizarEventoEnLista(actualizado);
      mensajeExito.value = "Los datos generales del borrador fueron actualizados.";
      return actualizado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
    }
  }

  async function publicarEvento(eventoId: string): Promise<EventoDto | null> {
    limpiarMensajes();
    limpiarResumenCancelacion();
    procesando.value = true;
    publicandoEventoId.value = eventoId;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const publicado = await clienteOrganizador.publicarEvento(organizadorId, eventoId);
      if (eventoActual.value?.id === publicado.id) {
        eventoActual.value = publicado;
      }
      sincronizarEventoEnLista(publicado);
      mensajeExito.value = `Evento "${publicado.nombre}" publicado en cartelera.`;
      return publicado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
      publicandoEventoId.value = null;
    }
  }

  async function cancelarEvento(eventoId: string): Promise<EventoCanceladoDto | null> {
    limpiarMensajes();
    limpiarResumenCancelacion();
    procesando.value = true;
    cancelandoEventoId.value = eventoId;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const resultado = await clienteOrganizador.cancelarEvento(organizadorId, eventoId);
      if (eventoActual.value?.id === resultado.evento.id) {
        eventoActual.value = resultado.evento;
      }
      sincronizarEventoEnLista(resultado.evento);
      ultimaCancelacion.value = resultado;
      mensajeExito.value = `Evento "${resultado.evento.nombre}" cancelado. Se procesaron las anulaciones y compensaciones correspondientes.`;
      return resultado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
      cancelandoEventoId.value = null;
    }
  }

  async function agregarLocalidad(
    eventoId: string,
    peticion: LocalidadPeticion,
  ): Promise<EventoDto | null> {
    limpiarMensajes();
    procesando.value = true;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const actualizado = await clienteOrganizador.agregarLocalidad(
        organizadorId,
        eventoId,
        peticion,
      );
      eventoActual.value = actualizado;
      sincronizarEventoEnLista(actualizado);
      mensajeExito.value = `Localidad "${peticion.nombre.trim()}" agregada al borrador.`;
      return actualizado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
    }
  }

  async function actualizarLocalidad(
    eventoId: string,
    localidadId: string,
    peticion: LocalidadPeticion,
  ): Promise<EventoDto | null> {
    limpiarMensajes();
    procesando.value = true;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const actualizado = await clienteOrganizador.actualizarLocalidad(
        organizadorId,
        eventoId,
        localidadId,
        peticion,
      );
      eventoActual.value = actualizado;
      sincronizarEventoEnLista(actualizado);
      mensajeExito.value = `Localidad "${peticion.nombre.trim()}" actualizada correctamente.`;
      return actualizado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
    }
  }

  async function eliminarLocalidad(
    eventoId: string,
    localidadId: string,
  ): Promise<EventoDto | null> {
    limpiarMensajes();
    procesando.value = true;

    try {
      const organizadorId = requerirOrganizadorSeleccionado();
      const actualizado = await clienteOrganizador.eliminarLocalidad(
        organizadorId,
        eventoId,
        localidadId,
      );
      eventoActual.value = actualizado;
      sincronizarEventoEnLista(actualizado);
      mensajeExito.value = "La localidad fue eliminada del borrador.";
      return actualizado;
    } catch (causa) {
      registrarError(causa);
      return null;
    } finally {
      procesando.value = false;
    }
  }

  return {
    organizadores,
    organizadorSeleccionadoId,
    eventos,
    eventoActual,
    cargandoOrganizadores,
    cargandoEventos,
    cargandoDetalle,
    procesando,
    publicandoEventoId,
    cancelandoEventoId,
    ultimaCancelacion,
    error,
    erroresCampos,
    mensajeExito,
    organizadorActual,
    hayOrganizadorSeleccionado,
    eventoActualEsBorrador,
    eventoActualEsCancelable,
    limpiarMensajes,
    limpiarResumenCancelacion,
    cargarOrganizadores,
    seleccionarOrganizador,
    cargarEventosPropios,
    registrarEvento,
    consultarEventoDetalle,
    editarEventoBorrador,
    publicarEvento,
    cancelarEvento,
    agregarLocalidad,
    actualizarLocalidad,
    eliminarLocalidad,
  };
});
