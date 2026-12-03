import { defineStore } from "pinia";
import { computed, ref } from "vue";

import {
  clienteComprador,
  esErrorApiComprador,
  type EventoCarteleraDto,
} from "../../api/comprador";
import {
  clienteDemoReloj,
  esErrorApiDemoReloj,
  type EstadoRelojDemoDto,
} from "../../api/demoReloj";

const ZONA_HORARIA_BOGOTA = "America/Bogota";

export function formatearPrecioCop(precioCop: number): string {
  const formato = new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(precioCop);
  return precioCop === 0 ? `${formato} COP (Entrada libre)` : `${formato} COP`;
}

export function formatearCupoDisponible(cupoDisponible: number): string {
  if (cupoDisponible <= 0) {
    return "Agotado (0 disponibles)";
  }
  return cupoDisponible === 1 ? "1 cupo disponible" : `${cupoDisponible} cupos disponibles`;
}

export function formatearFechaHoraBogota(fechaHoraIso: string): string {
  const fecha = new Date(fechaHoraIso);
  if (Number.isNaN(fecha.getTime())) {
    return fechaHoraIso;
  }
  return new Intl.DateTimeFormat("es-CO", {
    timeZone: ZONA_HORARIA_BOGOTA,
    year: "numeric",
    month: "2-digit",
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

function extraerMensajeError(causa: unknown, respaldo: string): string {
  if (esErrorApiComprador(causa) || esErrorApiDemoReloj(causa)) {
    return causa.message;
  }
  if (causa instanceof Error && causa.message.trim()) {
    return causa.message.trim();
  }
  return respaldo;
}

export const useCompradorStore = defineStore("comprador", () => {
  const eventos = ref<EventoCarteleraDto[]>([]);
  const eventoActual = ref<EventoCarteleraDto | null>(null);
  const busqueda = ref("");
  const fechaFiltro = ref("");

  const cargandoCartelera = ref(false);
  const cargandoDetalle = ref(false);
  const errorCartelera = ref<string | null>(null);
  const errorDetalle = ref<string | null>(null);

  const relojDemo = ref<EstadoRelojDemoDto | null>(null);
  const procesandoReloj = ref(false);
  const errorReloj = ref<string | null>(null);

  const relojDemoDisponible = computed<boolean>(() => relojDemo.value !== null);

  async function cargarCartelera(): Promise<void> {
    cargandoCartelera.value = true;
    errorCartelera.value = null;

    try {
      eventos.value = await clienteComprador.listarCartelera({
        busqueda: busqueda.value,
        fecha: fechaFiltro.value,
      });
    } catch (causa) {
      eventos.value = [];
      errorCartelera.value = extraerMensajeError(
        causa,
        "No fue posible cargar la cartelera pública en este momento.",
      );
    } finally {
      cargandoCartelera.value = false;
    }
  }

  async function limpiarFiltrosYRecargar(): Promise<void> {
    busqueda.value = "";
    fechaFiltro.value = "";
    await cargarCartelera();
  }

  async function consultarEventoDetalle(eventoId: string): Promise<EventoCarteleraDto | null> {
    cargandoDetalle.value = true;
    eventoActual.value = null;
    errorDetalle.value = null;

    try {
      const detalle = await clienteComprador.consultarEventoCartelera(eventoId);
      eventoActual.value = detalle;
      return detalle;
    } catch (causa) {
      eventoActual.value = null;
      errorDetalle.value = extraerMensajeError(
        causa,
        "El evento no está disponible en la cartelera pública.",
      );
      return null;
    } finally {
      cargandoDetalle.value = false;
    }
  }

  async function verificarRelojDemo(): Promise<void> {
    errorReloj.value = null;
    relojDemo.value = await clienteDemoReloj.consultarEstado();
  }

  async function refrescarVistasTrasCambioReloj(eventoIdDetalle?: string): Promise<void> {
    await cargarCartelera();
    if (eventoIdDetalle) {
      await consultarEventoDetalle(eventoIdDetalle);
    }
  }

  async function fijarRelojDemo(fechaHoraBogotaIso: string, eventoIdDetalle?: string): Promise<void> {
    procesandoReloj.value = true;
    errorReloj.value = null;

    try {
      relojDemo.value = await clienteDemoReloj.fijar({ fecha_hora: fechaHoraBogotaIso });
      await refrescarVistasTrasCambioReloj(eventoIdDetalle);
    } catch (causa) {
      errorReloj.value = extraerMensajeError(
        causa,
        "No fue posible fijar la fecha y hora simulada.",
      );
    } finally {
      procesandoReloj.value = false;
    }
  }

  async function avanzarRelojDemo(minutos: number, eventoIdDetalle?: string): Promise<void> {
    procesandoReloj.value = true;
    errorReloj.value = null;

    try {
      relojDemo.value = await clienteDemoReloj.avanzarMinutos({ minutos });
      await refrescarVistasTrasCambioReloj(eventoIdDetalle);
    } catch (causa) {
      errorReloj.value = extraerMensajeError(
        causa,
        "No fue posible avanzar los minutos en el reloj simulado.",
      );
    } finally {
      procesandoReloj.value = false;
    }
  }

  async function restablecerRelojDemo(eventoIdDetalle?: string): Promise<void> {
    procesandoReloj.value = true;
    errorReloj.value = null;

    try {
      relojDemo.value = await clienteDemoReloj.restablecer();
      await refrescarVistasTrasCambioReloj(eventoIdDetalle);
    } catch (causa) {
      errorReloj.value = extraerMensajeError(
        causa,
        "No fue posible restablecer el reloj de demostración.",
      );
    } finally {
      procesandoReloj.value = false;
    }
  }

  return {
    eventos,
    eventoActual,
    busqueda,
    fechaFiltro,
    cargandoCartelera,
    cargandoDetalle,
    errorCartelera,
    errorDetalle,
    relojDemo,
    relojDemoDisponible,
    procesandoReloj,
    errorReloj,
    cargarCartelera,
    limpiarFiltrosYRecargar,
    consultarEventoDetalle,
    verificarRelojDemo,
    fijarRelojDemo,
    avanzarRelojDemo,
    restablecerRelojDemo,
  };
});
