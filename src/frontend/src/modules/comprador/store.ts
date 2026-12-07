import { defineStore } from "pinia";
import { computed, ref } from "vue";

import {
  clienteComprador,
  esErrorApiComprador,
  resolverFormatoCodigoQr,
  type BoletaEmitidaDto,
  type CrearReservaPeticion,
  type DetalleCampoErrorComprador,
  type EstadoReserva,
  type EventoCarteleraDto,
  type ReservaCreadaDto,
  type ResultadoProcesoPagoDto,
} from "../../api/comprador";
import {
  clienteDemoReloj,
  esErrorApiDemoReloj,
  type EstadoRelojDemoDto,
} from "../../api/demoReloj";

const ZONA_HORARIA_BOGOTA = "America/Bogota";

const ETIQUETAS_ESTADO_RESERVA: Readonly<Record<EstadoReserva, string>> = {
  vigente: "Vigente",
  confirmada: "Confirmada",
  vencida: "Vencida",
  anulada: "Anulada",
};

export function etiquetaEstadoReserva(estado: EstadoReserva): string {
  return ETIQUETAS_ESTADO_RESERVA[estado];
}

export function formatearPrecioCop(precioCop: number): string {
  const formato = new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(precioCop);
  return precioCop === 0 ? `${formato} COP (Entrada libre)` : `${formato} COP`;
}

export function normalizarAdvertenciaSia(advertencia?: string | null): string | null {
  const texto = advertencia?.trim();
  return texto ? texto : null;
}

export function normalizarAdvertenciaEmision(advertencia?: string | null): string | null {
  const texto = advertencia?.trim();
  return texto ? texto : null;
}

export function construirDataUrlCodigoQr(
  boleta: Pick<BoletaEmitidaDto, "codigo_qr_imagen_base64" | "codigo_qr_formato">,
): string | null {
  const base64Limpio = boleta.codigo_qr_imagen_base64?.trim() ?? "";
  if (!base64Limpio) {
    return null;
  }
  const { mimeType } = resolverFormatoCodigoQr(boleta.codigo_qr_formato);
  return `data:${mimeType};base64,${base64Limpio}`;
}

export function obtenerExtensionCodigoQr(
  boleta: Pick<BoletaEmitidaDto, "codigo_qr_formato">,
): "svg" | "png" {
  return resolverFormatoCodigoQr(boleta.codigo_qr_formato).extensionArchivo;
}

export function construirNombreArchivoBoletaQr(
  boleta: Pick<BoletaEmitidaDto, "codigo" | "codigo_qr_formato">,
): string {
  const { extensionArchivo } = resolverFormatoCodigoQr(boleta.codigo_qr_formato);
  const codigoSeguro = boleta.codigo
    .trim()
    .replace(/[^A-Za-z0-9_-]+/g, "-")
    .replace(/^-+|-+$/g, "");
  const sufijo = codigoSeguro || "qr";
  return `boleta-${sufijo}.${extensionArchivo}`;
}

export function descargarArchivoCodigoQr(
  boleta: Pick<BoletaEmitidaDto, "codigo" | "codigo_qr_imagen_base64" | "codigo_qr_formato">,
): boolean {
  if (typeof document === "undefined") {
    return false;
  }
  const base64Limpio = boleta.codigo_qr_imagen_base64?.trim() ?? "";
  if (!base64Limpio) {
    return false;
  }

  const { mimeType } = resolverFormatoCodigoQr(boleta.codigo_qr_formato);
  const nombreArchivo = construirNombreArchivoBoletaQr(boleta);

  let urlDescarga: string;
  let revocarObjetoUrl = false;

  try {
    const binario = atob(base64Limpio);
    const bytes = new Uint8Array(binario.length);
    for (let indice = 0; indice < binario.length; indice += 1) {
      bytes[indice] = binario.charCodeAt(indice);
    }
    const blob = new Blob([bytes], { type: mimeType });
    urlDescarga = URL.createObjectURL(blob);
    revocarObjetoUrl = true;
  } catch {
    urlDescarga = `data:${mimeType};base64,${base64Limpio}`;
  }

  const enlace = document.createElement("a");
  enlace.href = urlDescarga;
  enlace.download = nombreArchivo;
  enlace.rel = "noopener";
  enlace.style.display = "none";
  document.body.appendChild(enlace);
  enlace.click();
  document.body.removeChild(enlace);

  if (revocarObjetoUrl) {
    const urlParaRevocar = urlDescarga;
    window.setTimeout(() => {
      URL.revokeObjectURL(urlParaRevocar);
    }, 1000);
  }
  return true;
}

export function tieneDescuentoSiaAplicado(
  reserva: Pick<ReservaCreadaDto, "aplico_descuento_sia" | "porcentaje_descuento_sia">,
): boolean {
  return reserva.aplico_descuento_sia && reserva.porcentaje_descuento_sia > 0;
}

export function formatearPorcentajeDescuentoSia(porcentaje: number): string {
  if (!Number.isFinite(porcentaje) || porcentaje <= 0) {
    return "0%";
  }
  const texto = Number.isInteger(porcentaje)
    ? porcentaje.toString()
    : Number(porcentaje.toFixed(2)).toString();
  return `${texto}%`;
}

export function formatearDetalleDescuentoSia(
  reserva: Pick<
    ReservaCreadaDto,
    "aplico_descuento_sia" | "porcentaje_descuento_sia" | "cantidad" | "advertencia_sia"
  >,
): string {
  if (tieneDescuentoSiaAplicado(reserva)) {
    const porcentaje = formatearPorcentajeDescuentoSia(reserva.porcentaje_descuento_sia);
    if (reserva.cantidad > 1) {
      return `Descuento institucional SIA del ${porcentaje} aplicado a 1 boleta (tarifa completa en las demás)`;
    }
    return `Descuento institucional SIA del ${porcentaje} aplicado a 1 boleta`;
  }
  if (normalizarAdvertenciaSia(reserva.advertencia_sia)) {
    return "Tarifa completa (0% — no fue posible validar el SIA)";
  }
  return "Sin descuento SIA (0% — tarifa de público general)";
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

export function reservaSigueVigenteEnInstante(
  expiraEnIso: string,
  instanteReferenciaIso?: string | null,
): boolean {
  const limiteMs = new Date(expiraEnIso).getTime();
  if (Number.isNaN(limiteMs)) {
    return true;
  }
  if (instanteReferenciaIso) {
    const referenciaMs = new Date(instanteReferenciaIso).getTime();
    if (!Number.isNaN(referenciaMs)) {
      return limiteMs > referenciaMs;
    }
  }
  return limiteMs > Date.now();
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

  const reservaActual = ref<ReservaCreadaDto | null>(null);
  const creandoReserva = ref(false);
  const errorReserva = ref<string | null>(null);
  const erroresCamposReserva = ref<DetalleCampoErrorComprador[]>([]);

  const resultadoPagoActual = ref<ResultadoProcesoPagoDto | null>(null);
  const procesandoPago = ref(false);
  const consultandoEstadoPago = ref(false);
  const errorPago = ref<string | null>(null);

  const relojDemo = ref<EstadoRelojDemoDto | null>(null);
  const procesandoReloj = ref(false);
  const errorReloj = ref<string | null>(null);

  const relojDemoDisponible = computed<boolean>(() => relojDemo.value !== null);
  const advertenciaSiaReservaActual = computed<string | null>(() =>
    normalizarAdvertenciaSia(reservaActual.value?.advertencia_sia),
  );
  const tieneDescuentoSiaReservaActual = computed<boolean>(() =>
    reservaActual.value ? tieneDescuentoSiaAplicado(reservaActual.value) : false,
  );
  const boletasEmitidasActuales = computed<BoletaEmitidaDto[]>(
    () => resultadoPagoActual.value?.boletas_emitidas ?? [],
  );
  const advertenciaEmisionActual = computed<string | null>(() =>
    normalizarAdvertenciaEmision(resultadoPagoActual.value?.advertencia_emision),
  );

  function limpiarMensajesReserva(): void {
    errorReserva.value = null;
    erroresCamposReserva.value = [];
  }

  function limpiarMensajesPago(): void {
    errorPago.value = null;
  }

  function limpiarEstadoPago(): void {
    resultadoPagoActual.value = null;
    limpiarMensajesPago();
  }

  function limpiarReservaActual(): void {
    reservaActual.value = null;
    limpiarMensajesReserva();
    limpiarEstadoPago();
  }

  function prepararContextoEvento(eventoId: string): void {
    limpiarMensajesReserva();
    limpiarMensajesPago();
    if (reservaActual.value && reservaActual.value.evento_id !== eventoId) {
      reservaActual.value = null;
      resultadoPagoActual.value = null;
    }
  }

  function sincronizarEventoEnCartelera(actualizado: EventoCarteleraDto): void {
    const indice = eventos.value.findIndex((item) => item.id === actualizado.id);
    if (indice >= 0) {
      eventos.value.splice(indice, 1, actualizado);
    }
  }

  async function sincronizarDisponibilidadEventoSilenciosa(eventoId: string): Promise<void> {
    try {
      const detalle = await clienteComprador.consultarEventoCartelera(eventoId);
      if (!eventoActual.value || eventoActual.value.id === eventoId) {
        eventoActual.value = detalle;
      }
      sincronizarEventoEnCartelera(detalle);
    } catch {
      // Conservar el estado visible de la vista si la recarga silenciosa falla.
    }
  }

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
      sincronizarEventoEnCartelera(detalle);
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

  async function crearReserva(peticion: CrearReservaPeticion): Promise<ReservaCreadaDto | null> {
    creandoReserva.value = true;
    limpiarMensajesReserva();
    limpiarEstadoPago();

    try {
      const creada = await clienteComprador.crearReserva(peticion);
      reservaActual.value = creada;
      await sincronizarDisponibilidadEventoSilenciosa(creada.evento_id);
      return creada;
    } catch (causa) {
      errorReserva.value = extraerMensajeError(
        causa,
        "No fue posible registrar la reserva temporal en este momento.",
      );
      erroresCamposReserva.value = esErrorApiComprador(causa) ? [...causa.errores] : [];
      if (esErrorApiComprador(causa) && causa.codigo === "cupo_insuficiente") {
        await sincronizarDisponibilidadEventoSilenciosa(peticion.evento_id);
      }
      return null;
    } finally {
      creandoReserva.value = false;
    }
  }

  async function sincronizarTrasResultadoPago(
    resultado: ResultadoProcesoPagoDto,
  ): Promise<void> {
    resultadoPagoActual.value = resultado;
    if (reservaActual.value && reservaActual.value.id === resultado.reserva_id) {
      reservaActual.value = {
        ...reservaActual.value,
        estado: resultado.reserva_estado,
        expira_en: resultado.expira_en,
      };
      if (resultado.reserva_estado !== "vigente") {
        await sincronizarDisponibilidadEventoSilenciosa(reservaActual.value.evento_id);
      }
    }
  }

  async function procesarPagoReserva(reservaId: string): Promise<ResultadoProcesoPagoDto | null> {
    procesandoPago.value = true;
    limpiarMensajesPago();

    try {
      const resultado = await clienteComprador.procesarPagoReserva(reservaId);
      await sincronizarTrasResultadoPago(resultado);
      return resultado;
    } catch (causa) {
      errorPago.value = extraerMensajeError(
        causa,
        "No fue posible procesar el pago de la reserva en este momento.",
      );
      return null;
    } finally {
      procesandoPago.value = false;
    }
  }

  async function consultarEstadoPagoReserva(
    reservaId: string,
  ): Promise<ResultadoProcesoPagoDto | null> {
    consultandoEstadoPago.value = true;
    limpiarMensajesPago();

    try {
      const resultado = await clienteComprador.consultarEstadoPagoReserva(reservaId);
      await sincronizarTrasResultadoPago(resultado);
      return resultado;
    } catch (causa) {
      errorPago.value = extraerMensajeError(
        causa,
        "No fue posible consultar el estado del pago en este momento.",
      );
      return null;
    } finally {
      consultandoEstadoPago.value = false;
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
    reservaActual,
    advertenciaSiaReservaActual,
    tieneDescuentoSiaReservaActual,
    creandoReserva,
    errorReserva,
    erroresCamposReserva,
    resultadoPagoActual,
    boletasEmitidasActuales,
    advertenciaEmisionActual,
    procesandoPago,
    consultandoEstadoPago,
    errorPago,
    relojDemo,
    relojDemoDisponible,
    procesandoReloj,
    errorReloj,
    limpiarMensajesReserva,
    limpiarMensajesPago,
    limpiarEstadoPago,
    limpiarReservaActual,
    prepararContextoEvento,
    cargarCartelera,
    limpiarFiltrosYRecargar,
    consultarEventoDetalle,
    crearReserva,
    procesarPagoReserva,
    consultarEstadoPagoReserva,
    verificarRelojDemo,
    fijarRelojDemo,
    avanzarRelojDemo,
    restablecerRelojDemo,
  };
});
