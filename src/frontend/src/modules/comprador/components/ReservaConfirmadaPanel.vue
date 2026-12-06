<script setup lang="ts">
import { computed } from "vue";

import type {
  ReservaCreadaDto,
  ResultadoProcesoPagoDto,
} from "../../../api/comprador";
import PagoReservaPanel from "./PagoReservaPanel.vue";
import {
  etiquetaEstadoReserva,
  formatearDetalleDescuentoSia,
  formatearFechaHoraBogota,
  formatearPorcentajeDescuentoSia,
  formatearPrecioCop,
  normalizarAdvertenciaSia,
  reservaSigueVigenteEnInstante,
  tieneDescuentoSiaAplicado,
} from "../store";

const props = withDefaults(
  defineProps<{
    reserva: ReservaCreadaDto;
    instanteRelojIso?: string | null;
    eventoFechaHoraInicio?: string | null;
    resultadoPago?: ResultadoProcesoPagoDto | null;
    procesandoPago?: boolean;
    consultandoEstadoPago?: boolean;
    errorPago?: string | null;
  }>(),
  {
    instanteRelojIso: null,
    eventoFechaHoraInicio: null,
    resultadoPago: null,
    procesandoPago: false,
    consultandoEstadoPago: false,
    errorPago: null,
  },
);

const emit = defineEmits<{
  cerrar: [];
  pagar: [];
  consultarEstadoPago: [];
}>();

const sigueVigenteSegunReloj = computed<boolean>(
  () =>
    props.reserva.estado === "vigente" &&
    reservaSigueVigenteEnInstante(props.reserva.expira_en, props.instanteRelojIso),
);

const plazoVencido = computed<boolean>(
  () =>
    props.reserva.estado === "vencida" ||
    (props.reserva.estado === "vigente" && !sigueVigenteSegunReloj.value),
);

const etiquetaEstadoVisual = computed<string>(() => {
  if (plazoVencido.value) {
    return "Plazo de 10 min vencido";
  }
  return etiquetaEstadoReserva(props.reserva.estado);
});

const descripcionCantidad = computed<string>(() =>
  props.reserva.cantidad === 1 ? "1 boleta" : `${props.reserva.cantidad} boletas`,
);

const advertenciaSia = computed<string | null>(() =>
  normalizarAdvertenciaSia(props.reserva.advertencia_sia),
);

const tieneDescuentoSia = computed<boolean>(() => tieneDescuentoSiaAplicado(props.reserva));

const detalleDescuentoSia = computed<string>(() => formatearDetalleDescuentoSia(props.reserva));
</script>

<template>
  <section
    class="panel-reserva"
    :class="plazoVencido ? 'panel-reserva--vencida' : 'panel-reserva--vigente'"
    role="status"
    aria-live="polite"
    aria-label="Resumen de la reserva temporal creada"
  >
    <div class="panel-reserva__cabecera">
      <div class="panel-reserva__titular">
        <span
          class="panel-reserva__insignia"
          :class="
            plazoVencido
              ? 'panel-reserva__insignia--vencida'
              : 'panel-reserva__insignia--vigente'
          "
        >
          {{ etiquetaEstadoVisual }}
        </span>
        <h2 class="panel-reserva__titulo">
          {{
            plazoVencido
              ? "La vigencia temporal de 10 minutos ha finalizado"
              : "¡Reserva temporal registrada por 10 minutos!"
          }}
        </h2>
      </div>

      <button type="button" class="boton-cerrar" @click="emit('cerrar')">
        Ocultar resumen
      </button>
    </div>

    <div
      v-if="advertenciaSia"
      class="panel-reserva__advertencia-sia"
      role="alert"
      aria-live="assertive"
    >
      <strong class="panel-reserva__advertencia-titulo">
        Aviso sobre la validación del descuento SIA
      </strong>
      <p class="panel-reserva__advertencia-texto">{{ advertenciaSia }}</p>
    </div>

    <dl class="panel-reserva__detalle">
      <div class="detalle-item detalle-item--ancho">
        <dt>Identificador de la reserva</dt>
        <dd>
          <code class="codigo-id">{{ reserva.id }}</code>
        </dd>
      </div>

      <div class="detalle-item">
        <dt>Evento y localidad</dt>
        <dd>{{ reserva.evento_nombre }} — {{ reserva.localidad_nombre }}</dd>
      </div>

      <div class="detalle-item">
        <dt>Cantidad apartada</dt>
        <dd>{{ descripcionCantidad }}</dd>
      </div>

      <div class="detalle-item">
        <dt>Comprador (documento)</dt>
        <dd>{{ reserva.comprador_documento }}</dd>
      </div>

      <div class="detalle-item">
        <dt>Monto total en COP</dt>
        <dd class="detalle-item__destacado">{{ formatearPrecioCop(reserva.monto_total_cop) }}</dd>
      </div>

      <div class="detalle-item">
        <dt>Descuento institucional SIA</dt>
        <dd class="detalle-item__sia">
          <span v-if="tieneDescuentoSia" class="insignia-descuento-sia">
            {{ formatearPorcentajeDescuentoSia(reserva.porcentaje_descuento_sia) }} en 1 boleta
          </span>
          <span :class="{ 'detalle-item__destacado': tieneDescuentoSia }">
            {{ detalleDescuentoSia }}
          </span>
        </dd>
      </div>

      <div class="detalle-item">
        <dt>Fecha y hora de creación</dt>
        <dd>{{ formatearFechaHoraBogota(reserva.creada_en) }} (America/Bogota)</dd>
      </div>

      <div class="detalle-item">
        <dt>Hora límite de expiración (10 min)</dt>
        <dd class="detalle-item__destacado">
          {{ formatearFechaHoraBogota(reserva.expira_en) }} (America/Bogota)
        </dd>
      </div>
    </dl>

    <p class="panel-reserva__nota">
      <template v-if="plazoVencido">
        El tiempo límite de 10 minutos ya se cumplió respecto al reloj activo: los cupos apartados y
        el conteo dentro del tope de 4 boletas quedaron liberados automáticamente.
      </template>
      <template v-else>
        Conserva el identificador de tu reserva para continuar al paso de confirmación y pago antes
        de las <strong>{{ formatearFechaHoraBogota(reserva.expira_en) }}</strong>. La disponibilidad
        del evento ya refleja este apartado.
      </template>
    </p>

    <PagoReservaPanel
      :reserva="reserva"
      :resultado-pago="resultadoPago"
      :procesando-pago="procesandoPago"
      :consultando-estado="consultandoEstadoPago"
      :error-pago="errorPago"
      :instante-reloj-iso="instanteRelojIso"
      :evento-fecha-hora-inicio="eventoFechaHoraInicio"
      @pagar="emit('pagar')"
      @consultar-estado="emit('consultarEstadoPago')"
    />
  </section>
</template>

<style scoped>
.panel-reserva {
  border-radius: var(--radio-base);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  border: 1px solid transparent;
}

.panel-reserva--vigente {
  background-color: var(--color-exito-fondo);
  border-color: #86efac;
}

.panel-reserva--vencida {
  background-color: #fffbeb;
  border-color: #fcd34d;
}

.panel-reserva__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.panel-reserva__titular {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.35rem;
}

.panel-reserva__insignia {
  display: inline-block;
  padding: 0.2rem 0.65rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 700;
}

.panel-reserva__insignia--vigente {
  background-color: #dcfce7;
  color: #166534;
  border: 1px solid #86efac;
}

.panel-reserva__insignia--vencida {
  background-color: #fef3c7;
  color: #92400e;
  border: 1px solid #f59e0b;
}

.panel-reserva__titulo {
  margin: 0;
  font-size: 1.15rem;
  color: var(--color-primario);
}

.boton-cerrar {
  border: 1px solid var(--color-borde);
  border-radius: 6px;
  padding: 0.38rem 0.75rem;
  background-color: var(--color-superficie);
  color: var(--color-texto);
  font: inherit;
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
}

.boton-cerrar:hover {
  background-color: #e2e8f0;
}

.panel-reserva__detalle {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.75rem 1rem;
  background-color: var(--color-superficie);
  border: 1px solid var(--color-borde);
  border-radius: 6px;
  padding: 0.95rem 1rem;
}

.detalle-item {
  display: flex;
  flex-direction: column;
  gap: 0.18rem;
}

.detalle-item--ancho {
  grid-column: 1 / -1;
}

.detalle-item dt {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.02em;
  color: var(--color-texto-secundario);
}

.detalle-item dd {
  margin: 0;
  font-size: 0.94rem;
  color: var(--color-texto);
}

.detalle-item__destacado {
  font-weight: 700;
  color: var(--color-primario);
}

.codigo-id {
  display: inline-block;
  padding: 0.15rem 0.45rem;
  border-radius: 4px;
  background-color: #f1f5f9;
  border: 1px solid var(--color-borde);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.86rem;
  word-break: break-all;
}

.panel-reserva__nota {
  margin: 0;
  font-size: 0.9rem;
  color: var(--color-texto);
}

.panel-reserva__advertencia-sia {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 0.85rem 1rem;
  border-radius: 6px;
  background-color: #fffbeb;
  border: 1px solid #f59e0b;
  color: #92400e;
}

.panel-reserva__advertencia-titulo {
  font-size: 0.9rem;
  font-weight: 700;
}

.panel-reserva__advertencia-texto {
  margin: 0;
  font-size: 0.88rem;
  line-height: 1.4;
}

.detalle-item__sia {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.3rem;
}

.insignia-descuento-sia {
  display: inline-block;
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
  background-color: #dbeafe;
  color: #1e40af;
  border: 1px solid #93c5fd;
}
</style>
