<script setup lang="ts">
import { computed } from "vue";

import type {
  BoletaEmitidaDto,
  ReservaCreadaDto,
  ResultadoProcesoPagoDto,
} from "../../../api/comprador";
import BoletasEmitidasPanel from "./BoletasEmitidasPanel.vue";
import {
  formatearFechaHoraBogota,
  formatearPrecioCop,
  normalizarAdvertenciaEmision,
  reservaSigueVigenteEnInstante,
} from "../store";

const props = withDefaults(
  defineProps<{
    reserva: ReservaCreadaDto;
    resultadoPago?: ResultadoProcesoPagoDto | null;
    procesandoPago?: boolean;
    consultandoEstado?: boolean;
    errorPago?: string | null;
    instanteRelojIso?: string | null;
    eventoFechaHoraInicio?: string | null;
  }>(),
  {
    resultadoPago: null,
    procesandoPago: false,
    consultandoEstado: false,
    errorPago: null,
    instanteRelojIso: null,
    eventoFechaHoraInicio: null,
  },
);

const emit = defineEmits<{
  pagar: [];
  consultarEstado: [];
}>();

const esGratuita = computed<boolean>(() => props.reserva.monto_total_cop === 0);

const sigueVigenteSegunReloj = computed<boolean>(
  () =>
    props.reserva.estado === "vigente" &&
    reservaSigueVigenteEnInstante(props.reserva.expira_en, props.instanteRelojIso),
);

const eventoYaInicio = computed<boolean>(() => {
  if (!props.eventoFechaHoraInicio || !props.instanteRelojIso) {
    return false;
  }
  const inicioMs = Date.parse(props.eventoFechaHoraInicio);
  const relojMs = Date.parse(props.instanteRelojIso);
  if (Number.isNaN(inicioMs) || Number.isNaN(relojMs)) {
    return false;
  }
  return relojMs >= inicioMs;
});

const estaConfirmada = computed<boolean>(
  () =>
    props.reserva.estado === "confirmada" ||
    props.resultadoPago?.reserva_estado === "confirmada",
);

const estaAnulada = computed<boolean>(
  () =>
    props.reserva.estado === "anulada" ||
    props.resultadoPago?.reserva_estado === "anulada",
);

const estaReembolsada = computed<boolean>(
  () => props.resultadoPago?.pago_estado === "reembolsado",
);

const plazoVencido = computed<boolean>(
  () =>
    !estaConfirmada.value &&
    (props.reserva.estado === "vencida" ||
      (props.reserva.estado === "vigente" && !sigueVigenteSegunReloj.value)),
);

const pagoPendiente = computed<boolean>(
  () => !estaConfirmada.value && props.resultadoPago?.pago_estado === "pendiente",
);

const pagoRechazado = computed<boolean>(
  () => !estaConfirmada.value && props.resultadoPago?.pago_estado === "rechazado",
);

const bloqueadoPorTiempoOEstado = computed<boolean>(
  () =>
    estaConfirmada.value ||
    estaAnulada.value ||
    estaReembolsada.value ||
    plazoVencido.value ||
    eventoYaInicio.value,
);

const puedeIniciarOReintentarPago = computed<boolean>(
  () => !bloqueadoPorTiempoOEstado.value && !pagoPendiente.value,
);

const puedeConsultarPendiente = computed<boolean>(
  () => pagoPendiente.value && !bloqueadoPorTiempoOEstado.value,
);

const boletasEmitidas = computed<BoletaEmitidaDto[]>(
  () => props.resultadoPago?.boletas_emitidas ?? [],
);

const advertenciaEmision = computed<string | null>(() =>
  normalizarAdvertenciaEmision(props.resultadoPago?.advertencia_emision),
);

const textoBotonPago = computed<string>(() => {
  if (props.procesandoPago) {
    return esGratuita.value ? "Confirmando reserva..." : "Procesando pago...";
  }
  if (esGratuita.value) {
    return "Confirmar reserva gratuita (0 COP)";
  }
  if (pagoRechazado.value) {
    return `Reintentar pago (${formatearPrecioCop(props.reserva.monto_total_cop)})`;
  }
  return `Pagar ${formatearPrecioCop(props.reserva.monto_total_cop)}`;
});
</script>

<template>
  <section class="panel-pago" aria-label="Pago y confirmación de reserva">
    <div class="panel-pago__cabecera">
      <div>
        <h3 class="panel-pago__titulo">
          <template v-if="estaConfirmada">Compra confirmada</template>
          <template v-else-if="esGratuita">Confirmación de entrada libre (0 COP)</template>
          <template v-else>Pago en línea sin contraseña</template>
        </h3>
        <p class="panel-pago__subtitulo">
          Monto fijado en la reserva:
          <strong>{{ formatearPrecioCop(reserva.monto_total_cop) }}</strong>
        </p>
      </div>

      <span
        v-if="resultadoPago?.pago_estado"
        class="panel-pago__estado"
        :class="`panel-pago__estado--${resultadoPago.pago_estado}`"
      >
        Pago {{ resultadoPago.pago_estado }}
      </span>
      <span
        v-else-if="estaConfirmada && esGratuita"
        class="panel-pago__estado panel-pago__estado--aprobado"
      >
        Entrada libre (0 COP)
      </span>
    </div>

    <div v-if="errorPago" class="panel-pago__alerta panel-pago__alerta--error" role="alert">
      <strong>No se pudo completar la operación</strong>
      <p>{{ errorPago }}</p>
    </div>

    <div
      v-if="!estaConfirmada && advertenciaEmision"
      class="panel-pago__alerta panel-pago__alerta--advertencia"
      role="alert"
    >
      <strong>Compra confirmada con aviso de entrega</strong>
      <p>{{ advertenciaEmision }}</p>
    </div>

    <div v-if="estaConfirmada" class="panel-pago__confirmacion">
      <p class="panel-pago__mensaje">
        {{
          resultadoPago?.mensaje ||
          "Tu reserva fue confirmada exitosamente."
        }}
      </p>

      <dl v-if="resultadoPago?.pago_id" class="panel-pago__metadatos">
        <div>
          <dt>Proveedor</dt>
          <dd>{{ resultadoPago.proveedor_pasarela || "Pasarela configurada" }}</dd>
        </div>
        <div>
          <dt>Referencia externa</dt>
          <dd><code>{{ resultadoPago.referencia_externa || "N/A" }}</code></dd>
        </div>
      </dl>

      <BoletasEmitidasPanel
        :boletas="boletasEmitidas"
        :evento-nombre="reserva.evento_nombre"
        :localidad-nombre="reserva.localidad_nombre"
        :porcentaje-descuento-sia="reserva.porcentaje_descuento_sia"
        :advertencia-emision="advertenciaEmision"
      />
    </div>

    <div v-else-if="bloqueadoPorTiempoOEstado" class="panel-pago__alerta panel-pago__alerta--aviso">
      <template v-if="eventoYaInicio">
        <strong>Pagos cerrados por inicio del evento</strong>
        <p>
          El evento alcanzó su hora de inicio. Ya no es posible iniciar ni reintentar pagos sobre
          esta reserva.
          <template v-if="pagoPendiente">
            Cualquier aprobación posterior del pago pendiente será atendida por confirmación tardía.
          </template>
        </p>
      </template>
      <template v-else-if="plazoVencido">
        <strong>Plazo de 10 minutos vencido</strong>
        <p>
          La reserva expiró a las {{ formatearFechaHoraBogota(reserva.expira_en) }}. No es posible
          procesar nuevos pagos.
          <template v-if="pagoPendiente">
            Cualquier aprobación posterior del pago pendiente será atendida por confirmación tardía.
          </template>
        </p>
      </template>
      <template v-else-if="estaAnulada">
        <strong>Reserva anulada</strong>
        <p>La reserva se encuentra anulada y no admite pagos.</p>
      </template>
      <template v-else-if="estaReembolsada">
        <strong>Pago reembolsado</strong>
        <p>El pago previo quedó en estado reembolsado y la reserva no admite nuevos cobros.</p>
      </template>
    </div>

    <div v-else-if="pagoPendiente" class="panel-pago__pendiente">
      <p class="panel-pago__mensaje">
        {{
          resultadoPago?.mensaje ||
          "El pago está pendiente de confirmación en la pasarela. Para evitar doble cobro, no puedes iniciar otro intento mientras continúe pendiente."
        }}
      </p>
      <dl class="panel-pago__metadatos">
        <div>
          <dt>Proveedor</dt>
          <dd>{{ resultadoPago?.proveedor_pasarela || "Pasarela configurada" }}</dd>
        </div>
        <div>
          <dt>Referencia</dt>
          <dd><code>{{ resultadoPago?.referencia_externa || "N/A" }}</code></dd>
        </div>
        <div>
          <dt>Vigencia original</dt>
          <dd>{{ formatearFechaHoraBogota(reserva.expira_en) }} (no se extiende)</dd>
        </div>
      </dl>

      <div class="panel-pago__acciones">
        <button
          type="button"
          class="boton boton--secundario"
          :disabled="!puedeConsultarPendiente || consultandoEstado"
          @click="emit('consultarEstado')"
        >
          {{ consultandoEstado ? "Consultando estado..." : "Consultar estado del pago" }}
        </button>
      </div>
    </div>

    <div v-else class="panel-pago__acciones-contenedor">
      <p v-if="pagoRechazado" class="panel-pago__alerta panel-pago__alerta--aviso">
        <strong>Pago rechazado ({{ resultadoPago?.referencia_externa || "sin referencia" }})</strong>
        <span>
          {{ resultadoPago?.mensaje }} Puedes reintentar antes de las
          {{ formatearFechaHoraBogota(reserva.expira_en) }}.
        </span>
      </p>

      <div class="panel-pago__acciones">
        <button
          type="button"
          class="boton boton--primario"
          :disabled="!puedeIniciarOReintentarPago || procesandoPago"
          @click="emit('pagar')"
        >
          {{ textoBotonPago }}
        </button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.panel-pago {
  border-top: 1px solid rgba(15, 23, 42, 0.12);
  padding-top: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.panel-pago__cabecera {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.panel-pago__titulo {
  margin: 0;
  font-size: 1rem;
  color: var(--color-texto);
}

.panel-pago__subtitulo {
  margin: 0.2rem 0 0;
  font-size: 0.9rem;
  color: var(--color-texto-secundario);
}

.panel-pago__estado {
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
}

.panel-pago__estado--aprobado {
  background-color: #dcfce7;
  color: #166534;
}

.panel-pago__estado--pendiente {
  background-color: #fef3c7;
  color: #92400e;
}

.panel-pago__estado--rechazado,
.panel-pago__estado--reembolsado {
  background-color: #fee2e2;
  color: #991b1b;
}

.panel-pago__alerta {
  border-radius: var(--radio-base);
  padding: 0.75rem 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.9rem;
}

.panel-pago__alerta p {
  margin: 0;
}

.panel-pago__alerta--error {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}

.panel-pago__alerta--advertencia,
.panel-pago__alerta--aviso {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
}

.panel-pago__mensaje {
  margin: 0;
  font-size: 0.92rem;
  color: var(--color-texto);
}

.panel-pago__metadatos {
  margin: 0.5rem 0 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.6rem;
  background-color: rgba(255, 255, 255, 0.75);
  border: 1px solid rgba(15, 23, 42, 0.1);
  border-radius: var(--radio-base);
  padding: 0.7rem;
}

.panel-pago__metadatos dt {
  font-size: 0.75rem;
  color: var(--color-texto-secundario);
}

.panel-pago__metadatos dd {
  margin: 0.15rem 0 0;
  font-size: 0.88rem;
  font-weight: 600;
}

.panel-pago__acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.panel-pago__confirmacion {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.panel-pago__acciones-contenedor {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.boton {
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 0.55rem 1rem;
  font: inherit;
  font-size: 0.92rem;
  font-weight: 600;
  cursor: pointer;
}

.boton:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.boton--primario {
  background-color: var(--color-primario);
  color: #ffffff;
}

.boton--primario:hover:not(:disabled) {
  background-color: var(--color-primario-claro);
}

.boton--secundario {
  background-color: var(--color-superficie);
  border-color: var(--color-borde);
  color: var(--color-texto);
}

.boton--secundario:hover:not(:disabled) {
  background-color: #e2e8f0;
}
</style>
