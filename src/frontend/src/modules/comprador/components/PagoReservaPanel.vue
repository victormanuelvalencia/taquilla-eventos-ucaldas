<script setup lang="ts">
import { computed } from "vue";

import type {
  BoletaEmitidaDto,
  ConfirmacionTardiaResultadoDto,
  ReservaCreadaDto,
  ResultadoProcesoPagoDto,
} from "../../../api/comprador";
import BoletasEmitidasPanel from "./BoletasEmitidasPanel.vue";
import {
  etiquetaAccionConfirmacionTardia,
  formatearFechaHoraBogota,
  formatearPrecioCop,
  instanteAlcanzoInicioEvento,
  mismaReferenciaPago,
  normalizarAdvertenciaEmision,
  reservaSigueVigenteEnInstante,
  useCompradorStore,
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

const store = useCompradorStore();

const esGratuita = computed<boolean>(() => props.reserva.monto_total_cop === 0);

const confirmacionTardiaAsociada = computed<ConfirmacionTardiaResultadoDto | null>(() => {
  const resultadoTardio = store.resultadoConfirmacionTardia;
  const refTardia = store.referenciaConfirmacionTardia;
  if (!resultadoTardio || !refTardia) {
    return null;
  }
  if (
    mismaReferenciaPago(
      refTardia.proveedor_pasarela,
      refTardia.referencia_externa,
      props.resultadoPago?.proveedor_pasarela,
      props.resultadoPago?.referencia_externa,
    )
  ) {
    return resultadoTardio;
  }
  return null;
});

const sigueVigenteSegunReloj = computed<boolean>(
  () =>
    props.reserva.estado === "vigente" &&
    reservaSigueVigenteEnInstante(props.reserva.expira_en, props.instanteRelojIso),
);

const eventoYaInicio = computed<boolean>(() =>
  instanteAlcanzoInicioEvento(props.eventoFechaHoraInicio, props.instanteRelojIso),
);

const estaConfirmada = computed<boolean>(
  () =>
    props.reserva.estado === "confirmada" ||
    props.resultadoPago?.reserva_estado === "confirmada" ||
    confirmacionTardiaAsociada.value?.reserva_estado === "confirmada",
);

const estaAnulada = computed<boolean>(
  () =>
    props.reserva.estado === "anulada" ||
    props.resultadoPago?.reserva_estado === "anulada",
);

const estaReembolsada = computed<boolean>(
  () =>
    !estaConfirmada.value &&
    (props.resultadoPago?.pago_estado === "reembolsado" ||
      confirmacionTardiaAsociada.value?.pago_estado === "reembolsado"),
);

const estadoPagoVisible = computed(
  () => confirmacionTardiaAsociada.value?.pago_estado ?? props.resultadoPago?.pago_estado ?? null,
);

const plazoVencido = computed<boolean>(
  () =>
    !estaConfirmada.value &&
    (props.reserva.estado === "vencida" ||
      (props.reserva.estado === "vigente" && !sigueVigenteSegunReloj.value)),
);

const pagoPendiente = computed<boolean>(
  () => !estaConfirmada.value && !estaReembolsada.value && estadoPagoVisible.value === "pendiente",
);

const pagoRechazado = computed<boolean>(
  () => !estaConfirmada.value && !estaReembolsada.value && estadoPagoVisible.value === "rechazado",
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

const puedeSimularConfirmacionTardia = computed<boolean>(() =>
  Boolean(
    store.relojDemoDisponible &&
      props.resultadoPago?.proveedor_pasarela?.trim() &&
      props.resultadoPago?.referencia_externa?.trim(),
  ),
);

const boletasEmitidas = computed<BoletaEmitidaDto[]>(() => {
  if ((confirmacionTardiaAsociada.value?.boletas_emitidas.length ?? 0) > 0) {
    return confirmacionTardiaAsociada.value?.boletas_emitidas ?? [];
  }
  return props.resultadoPago?.boletas_emitidas ?? [];
});

const advertenciaEmision = computed<string | null>(() =>
  normalizarAdvertenciaEmision(
    confirmacionTardiaAsociada.value?.advertencia ?? props.resultadoPago?.advertencia_emision,
  ),
);

const motivoReembolso = computed<string>(
  () =>
    confirmacionTardiaAsociada.value?.motivo?.trim() ||
    "La confirmación tardía no cumplió todas las reglas de cupo, horario, tope o beneficio SIA; se ejecutó el reembolso automático sin emitir boletas.",
);

async function ejecutarSimulacionConfirmacionTardia(): Promise<void> {
  const proveedor = props.resultadoPago?.proveedor_pasarela?.trim() ?? "";
  const referencia = props.resultadoPago?.referencia_externa?.trim() ?? "";
  if (!proveedor || !referencia) {
    return;
  }
  await store.procesarConfirmacionTardia(
    {
      proveedor_pasarela: proveedor,
      referencia_externa: referencia,
    },
    props.reserva.evento_id,
  );
}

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
          <template v-if="estaConfirmada">
            {{
              confirmacionTardiaAsociada
                ? "Compra confirmada por confirmación tardía"
                : "Compra confirmada"
            }}
          </template>
          <template v-else-if="estaReembolsada">Pago reembolsado por compensación</template>
          <template v-else-if="esGratuita">Confirmación de entrada libre (0 COP)</template>
          <template v-else>Pago en línea sin contraseña</template>
        </h3>
        <p class="panel-pago__subtitulo">
          Monto fijado en la reserva:
          <strong>{{ formatearPrecioCop(reserva.monto_total_cop) }}</strong>
        </p>
      </div>

      <span
        v-if="estadoPagoVisible"
        class="panel-pago__estado"
        :class="`panel-pago__estado--${estadoPagoVisible}`"
      >
        Pago {{ estadoPagoVisible }}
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
      v-if="store.errorConfirmacionTardia && !estaConfirmada && !estaReembolsada"
      class="panel-pago__alerta panel-pago__alerta--error"
      role="alert"
    >
      <strong>Incidencia al procesar la confirmación tardía / compensación</strong>
      <p>{{ store.errorConfirmacionTardia }}</p>
    </div>

    <div
      v-if="!estaConfirmada && !estaReembolsada && advertenciaEmision"
      class="panel-pago__alerta panel-pago__alerta--advertencia"
      role="alert"
    >
      <strong>Compra confirmada con aviso de entrega</strong>
      <p>{{ advertenciaEmision }}</p>
    </div>

    <div v-if="estaConfirmada" class="panel-pago__confirmacion">
      <div class="panel-pago__fila-estado">
        <p class="panel-pago__mensaje">
          {{
            resultadoPago?.mensaje ||
            "Tu reserva fue confirmada exitosamente."
          }}
        </p>
        <span
          v-if="confirmacionTardiaAsociada"
          class="panel-pago__insignia-tardia"
        >
          {{ etiquetaAccionConfirmacionTardia(confirmacionTardiaAsociada.accion) }}
        </span>
      </div>

      <p
        v-if="confirmacionTardiaAsociada?.motivo"
        class="panel-pago__nota-detalle"
      >
        {{ confirmacionTardiaAsociada.motivo }}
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

      <p
        v-if="boletasEmitidas.length === 0 && !advertenciaEmision"
        class="panel-pago__nota-detalle"
      >
        Tu compra quedó confirmada y las boletas con código QR fueron enviadas al canal de
        mensajería configurado.
      </p>

      <div
        v-if="puedeSimularConfirmacionTardia && confirmacionTardiaAsociada"
        class="panel-pago__demo-tardia"
      >
        <span class="panel-pago__demo-etiqueta">
          Modo demo: reenviar la misma confirmación para comprobar idempotencia (sin duplicar
          boletas ni cobros)
        </span>
        <button
          type="button"
          class="boton boton--secundario"
          :disabled="store.procesandoConfirmacionTardia"
          @click="ejecutarSimulacionConfirmacionTardia"
        >
          {{
            store.procesandoConfirmacionTardia
              ? "Reenviando..."
              : "Reenviar confirmación tardía (idempotencia)"
          }}
        </button>
      </div>
    </div>

    <div v-else-if="estaReembolsada" class="panel-pago__reembolso">
      <div class="panel-pago__alerta panel-pago__alerta--error" role="status">
        <div class="panel-pago__fila-estado">
          <strong>Reembolso automático ejecutado — sin emisión de boletas</strong>
          <span
            v-if="confirmacionTardiaAsociada"
            class="panel-pago__insignia-tardia panel-pago__insignia-tardia--reembolso"
          >
            {{ etiquetaAccionConfirmacionTardia(confirmacionTardiaAsociada.accion) }}
          </span>
        </div>
        <p>{{ motivoReembolso }}</p>
      </div>

      <div
        v-if="advertenciaEmision"
        class="panel-pago__alerta panel-pago__alerta--advertencia"
        role="alert"
      >
        <strong>Aviso en la notificación del reembolso</strong>
        <p>{{ advertenciaEmision }}</p>
      </div>

      <p v-else class="panel-pago__nota-detalle">
        La notificación del reembolso automático fue enviada por el servicio de mensajería al
        comprador y la reserva permanece sin confirmar ni consumir cupos.
      </p>

      <dl class="panel-pago__metadatos">
        <div>
          <dt>Pasarela reembolsada</dt>
          <dd>{{ resultadoPago?.proveedor_pasarela || "Pasarela configurada" }}</dd>
        </div>
        <div>
          <dt>Referencia externa</dt>
          <dd><code>{{ resultadoPago?.referencia_externa || "N/A" }}</code></dd>
        </div>
        <div>
          <dt>Monto reembolsado</dt>
          <dd>{{ formatearPrecioCop(reserva.monto_total_cop) }}</dd>
        </div>
      </dl>

      <div v-if="puedeSimularConfirmacionTardia" class="panel-pago__demo-tardia">
        <span class="panel-pago__demo-etiqueta">
          Modo demo: reenviar la misma confirmación para comprobar idempotencia (sin repetir
          reembolso ni notificaciones)
        </span>
        <button
          type="button"
          class="boton boton--secundario"
          :disabled="store.procesandoConfirmacionTardia"
          @click="ejecutarSimulacionConfirmacionTardia"
        >
          {{
            store.procesandoConfirmacionTardia
              ? "Reenviando..."
              : "Reenviar confirmación tardía (idempotencia)"
          }}
        </button>
      </div>
    </div>

    <div v-else-if="bloqueadoPorTiempoOEstado" class="panel-pago__bloqueo-contenedor">
      <div class="panel-pago__alerta panel-pago__alerta--aviso">
        <template v-if="eventoYaInicio">
          <strong>Pagos cerrados por inicio del evento</strong>
          <p>
            El evento alcanzó su hora de inicio. Ya no es posible iniciar ni reintentar pagos sobre
            esta reserva.
            <template v-if="pagoPendiente">
              Cualquier aprobación posterior del pago pendiente será atendida por confirmación
              tardía (compensación automática).
            </template>
          </p>
        </template>
        <template v-else-if="plazoVencido">
          <strong>Plazo de 10 minutos vencido</strong>
          <p>
            La reserva expiró a las {{ formatearFechaHoraBogota(reserva.expira_en) }}. No es posible
            procesar nuevos pagos.
            <template v-if="pagoPendiente">
              Cualquier aprobación posterior del pago pendiente será atendida por confirmación
              tardía.
            </template>
          </p>
        </template>
        <template v-else-if="estaAnulada">
          <strong>Reserva anulada</strong>
          <p>La reserva se encuentra anulada y no admite pagos.</p>
        </template>
      </div>

      <template v-if="pagoPendiente">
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
            <dd>{{ formatearFechaHoraBogota(reserva.expira_en) }} (vencida)</dd>
          </div>
        </dl>

        <div class="panel-pago__acciones">
          <button
            type="button"
            class="boton boton--secundario"
            :disabled="consultandoEstado"
            @click="emit('consultarEstado')"
          >
            {{ consultandoEstado ? "Consultando estado..." : "Refrescar estado del pago" }}
          </button>

          <button
            v-if="puedeSimularConfirmacionTardia"
            type="button"
            class="boton boton--primario"
            :disabled="store.procesandoConfirmacionTardia"
            @click="ejecutarSimulacionConfirmacionTardia"
          >
            {{
              store.procesandoConfirmacionTardia
                ? "Procesando confirmación tardía..."
                : "Simular confirmación tardía aprobada (Modo Demo)"
            }}
          </button>
        </div>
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

.panel-pago__confirmacion,
.panel-pago__reembolso,
.panel-pago__bloqueo-contenedor {
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
}

.panel-pago__fila-estado {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.panel-pago__insignia-tardia {
  display: inline-block;
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 700;
  background-color: #dbeafe;
  color: #1e40af;
  border: 1px solid #93c5fd;
}

.panel-pago__insignia-tardia--reembolso {
  background-color: #fee2e2;
  color: #991b1b;
  border-color: #fca5a5;
}

.panel-pago__nota-detalle {
  margin: 0;
  font-size: 0.86rem;
  color: var(--color-texto-secundario);
}

.panel-pago__demo-tardia {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem;
  padding: 0.7rem 0.85rem;
  border-radius: var(--radio-base);
  background-color: #f8fafc;
  border: 1px dashed #94a3b8;
}

.panel-pago__demo-etiqueta {
  font-size: 0.82rem;
  color: var(--color-texto-secundario);
  max-width: 60ch;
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
