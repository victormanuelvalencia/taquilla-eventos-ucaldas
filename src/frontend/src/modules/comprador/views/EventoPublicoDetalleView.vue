<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";

import type { CrearReservaPeticion, ReservaCreadaDto } from "../../../api/comprador";
import BoletasEmitidasPanel from "../components/BoletasEmitidasPanel.vue";
import ReservaConfirmadaPanel from "../components/ReservaConfirmadaPanel.vue";
import ReservaForm from "../components/ReservaForm.vue";
import {
  etiquetaAccionConfirmacionTardia,
  etiquetaEstadoReserva,
  formatearCupoDisponible,
  formatearPrecioCop,
  mismaReferenciaPago,
  normalizarAdvertenciaEmision,
  useCompradorStore,
} from "../store";

const props = defineProps<{
  eventoId: string;
}>();

const store = useCompradorStore();

const localidadPreseleccionadaId = ref("");
const claveExitoReserva = ref(0);
const contenedorFormularioRef = ref<HTMLElement | null>(null);
const proveedorDemo = ref<"simulada_a" | "simulada_b">("simulada_a");
const referenciaDemo = ref("");

const reservaDelEvento = computed<ReservaCreadaDto | null>(() => {
  if (store.reservaActual && store.reservaActual.evento_id === props.eventoId) {
    return store.reservaActual;
  }
  return null;
});

const fechaHoraInicioEvento = computed<string | null>(
  () => store.eventoActual?.fecha_hora_inicio ?? store.ultimoInicioEventoActual,
);

const pagoActualCoincideConDemo = computed<boolean>(() =>
  Boolean(
    reservaDelEvento.value &&
      store.resultadoPagoActual?.proveedor_pasarela &&
      store.resultadoPagoActual?.referencia_externa,
  ),
);

const resultadoDemoYaReflejadoEnReserva = computed<boolean>(() =>
  Boolean(
    reservaDelEvento.value &&
      store.referenciaConfirmacionTardia &&
      mismaReferenciaPago(
        store.referenciaConfirmacionTardia.proveedor_pasarela,
        store.referenciaConfirmacionTardia.referencia_externa,
        store.resultadoPagoActual?.proveedor_pasarela,
        store.resultadoPagoActual?.referencia_externa,
      ),
  ),
);

const advertenciaResultadoDemo = computed<string | null>(() =>
  normalizarAdvertenciaEmision(store.resultadoConfirmacionTardia?.advertencia),
);

function sincronizarLocalidadPreseleccionada(): void {
  const lista = store.eventoActual?.localidades ?? [];
  if (lista.some((loc) => loc.id === localidadPreseleccionadaId.value)) {
    return;
  }
  const primeraDisponible = lista.find((loc) => loc.cupo_disponible > 0);
  localidadPreseleccionadaId.value = primeraDisponible?.id ?? lista[0]?.id ?? "";
}

async function cargarDetalle(): Promise<void> {
  await store.consultarEventoDetalle(props.eventoId);
  sincronizarLocalidadPreseleccionada();
}

function elegirLocalidadParaReserva(localidadId: string): void {
  localidadPreseleccionadaId.value = localidadId;
  store.limpiarMensajesReserva();
  contenedorFormularioRef.value?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function manejarCrearReserva(peticion: CrearReservaPeticion): Promise<void> {
  const creada = await store.crearReserva(peticion);
  if (creada !== null) {
    claveExitoReserva.value += 1;
    sincronizarLocalidadPreseleccionada();
  }
}

function cargarReferenciaPagoActualEnDemo(): void {
  const proveedor = store.resultadoPagoActual?.proveedor_pasarela?.trim().toLowerCase();
  const referencia = store.resultadoPagoActual?.referencia_externa?.trim();
  if (!proveedor || !referencia) {
    return;
  }
  if (proveedor === "simulada_a" || proveedor === "simulada_b") {
    proveedorDemo.value = proveedor;
  }
  referenciaDemo.value = referencia;
}

async function manejarConfirmacionTardiaDemo(): Promise<void> {
  await store.procesarConfirmacionTardia(
    {
      proveedor_pasarela: proveedorDemo.value,
      referencia_externa: referenciaDemo.value,
    },
    props.eventoId,
  );
  sincronizarLocalidadPreseleccionada();
}

onMounted(async () => {
  store.prepararContextoEvento(props.eventoId);
  await cargarDetalle();
});

watch(
  () => store.eventoActual,
  () => {
    sincronizarLocalidadPreseleccionada();
  },
);

watch(
  () => props.eventoId,
  async (nuevoEventoId) => {
    localidadPreseleccionadaId.value = "";
    referenciaDemo.value = "";
    store.prepararContextoEvento(nuevoEventoId);
    await cargarDetalle();
  },
);
</script>

<template>
  <section class="vista-detalle-publico">
    <div class="barra-superior">
      <RouterLink class="enlace-volver" to="/cartelera">
        &larr; Volver a la cartelera
      </RouterLink>

      <button
        type="button"
        class="boton boton--secundario"
        :disabled="store.cargandoDetalle || store.creandoReserva"
        @click="cargarDetalle"
      >
        {{ store.cargandoDetalle ? "Actualizando..." : "Actualizar disponibilidad" }}
      </button>
    </div>

    <ReservaConfirmadaPanel
      v-if="reservaDelEvento"
      :reserva="reservaDelEvento"
      :instante-reloj-iso="store.relojDemo?.fecha_hora_utc ?? null"
      :evento-fecha-hora-inicio="fechaHoraInicioEvento"
      :resultado-pago="store.resultadoPagoActual"
      :procesando-pago="store.procesandoPago"
      :consultando-estado-pago="store.consultandoEstadoPago"
      :error-pago="store.errorPago"
      @cerrar="store.limpiarReservaActual()"
      @pagar="store.procesarPagoReserva(reservaDelEvento.id)"
      @consultar-estado-pago="store.consultarEstadoPagoReserva(reservaDelEvento.id)"
    />

    <section v-if="store.cargandoDetalle" class="tarjeta estado-mensaje">
      Consultando disponibilidad actualizada del evento...
    </section>

    <section v-else-if="store.errorDetalle" class="tarjeta alerta-uniforme" role="alert">
      <h1 class="alerta-uniforme__titulo">Evento no disponible</h1>
      <p class="alerta-uniforme__texto">{{ store.errorDetalle }}</p>
      <RouterLink class="boton boton--primario enlace-boton" to="/cartelera">
        Explorar eventos vigentes
      </RouterLink>
    </section>

    <template v-else-if="store.eventoActual">
      <section class="tarjeta resumen-evento">
        <h1 class="resumen-evento__titulo">{{ store.eventoActual.nombre }}</h1>
        <p class="resumen-evento__meta">
          <span><strong>Fecha:</strong> {{ store.eventoActual.fecha }}</span>
          <span><strong>Hora de inicio:</strong> {{ store.eventoActual.hora_inicio }} (America/Bogota)</span>
          <span><strong>Lugar:</strong> {{ store.eventoActual.lugar }}</span>
        </p>
      </section>

      <section class="tarjeta" aria-label="Disponibilidad por localidad">
        <h2 class="seccion-titulo">Localidades y cupos disponibles</h2>

        <div class="tabla-contenedor">
          <table class="tabla">
            <thead>
              <tr>
                <th>Localidad</th>
                <th>Precio (COP)</th>
                <th>Disponibilidad</th>
                <th>Acción</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="loc in store.eventoActual.localidades" :key="loc.id">
                <td class="tabla__principal">{{ loc.nombre }}</td>
                <td>{{ formatearPrecioCop(loc.precio_cop) }}</td>
                <td>
                  <span
                    class="insignia-cupo"
                    :class="
                      loc.cupo_disponible === 0
                        ? 'insignia-cupo--agotado'
                        : 'insignia-cupo--disponible'
                    "
                  >
                    {{ formatearCupoDisponible(loc.cupo_disponible) }}
                  </span>
                </td>
                <td>
                  <button
                    type="button"
                    class="boton boton--compacto"
                    :class="
                      localidadPreseleccionadaId === loc.id && loc.cupo_disponible > 0
                        ? 'boton--primario'
                        : 'boton--secundario'
                    "
                    :disabled="loc.cupo_disponible === 0 || store.creandoReserva"
                    @click="elegirLocalidadParaReserva(loc.id)"
                  >
                    {{
                      loc.cupo_disponible === 0
                        ? "Agotada"
                        : localidadPreseleccionadaId === loc.id
                          ? "Seleccionada"
                          : "Elegir localidad"
                    }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <div ref="contenedorFormularioRef">
        <ReservaForm
          :evento-id="store.eventoActual.id"
          :localidades="store.eventoActual.localidades"
          :localidad-preseleccionada-id="localidadPreseleccionadaId"
          :procesando="store.creandoReserva"
          :error-servidor="store.errorReserva"
          :errores-campos="store.erroresCamposReserva"
          :clave-exito="claveExitoReserva"
          @reservar="manejarCrearReserva"
          @limpiar-error="store.limpiarMensajesReserva()"
        />
      </div>
    </template>

    <section
      v-if="store.relojDemoDisponible"
      class="tarjeta panel-demo-cu07"
      aria-label="Panel de demostración de confirmación tardía y compensación"
    >
      <div class="panel-demo-cu07__cabecera">
        <div>
          <span class="panel-demo-cu07__insignia">Modo Demo ESC-03 (CU-07)</span>
          <h2 class="panel-demo-cu07__titulo">
            Demostración de confirmación tardía y compensación automática
          </h2>
          <p class="panel-demo-cu07__descripcion">
            Simula la llegada de una notificación aprobada desde la pasarela para una reserva con
            pago pendiente (<code>POST /api/pagos/confirmacion-tardia</code>) sin cuentas ni
            contraseñas.
          </p>
        </div>

        <button
          v-if="pagoActualCoincideConDemo"
          type="button"
          class="boton boton--secundario boton--compacto"
          :disabled="store.procesandoConfirmacionTardia"
          @click="cargarReferenciaPagoActualEnDemo"
        >
          Usar pago de reserva actual
        </button>
      </div>

      <form class="panel-demo-cu07__form" @submit.prevent="manejarConfirmacionTardiaDemo">
        <label class="campo-demo">
          <span class="campo-demo__etiqueta">Proveedor de pasarela</span>
          <select
            v-model="proveedorDemo"
            class="campo-demo__entrada"
            :disabled="store.procesandoConfirmacionTardia"
          >
            <option value="simulada_a">simulada_a (PasarelaSimuladaA)</option>
            <option value="simulada_b">simulada_b (PasarelaSimuladaB)</option>
          </select>
        </label>

        <label class="campo-demo campo-demo--referencia">
          <span class="campo-demo__etiqueta">Referencia externa</span>
          <input
            v-model="referenciaDemo"
            type="text"
            class="campo-demo__entrada"
            placeholder="Ej. REF-A-DEMO-701 o REF-B-DEMO-707"
            :disabled="store.procesandoConfirmacionTardia"
          />
        </label>

        <div class="panel-demo-cu07__acciones">
          <button
            type="submit"
            class="boton boton--primario"
            :disabled="store.procesandoConfirmacionTardia || !referenciaDemo.trim()"
          >
            {{
              store.procesandoConfirmacionTardia
                ? "Procesando..."
                : "Enviar confirmación tardía"
            }}
          </button>
        </div>
      </form>

      <div
        v-if="store.errorConfirmacionTardia"
        class="alerta-demo alerta-demo--error"
        role="alert"
      >
        <strong>No se pudo completar la confirmación tardía</strong>
        <p>{{ store.errorConfirmacionTardia }}</p>
      </div>

      <div
        v-if="store.resultadoConfirmacionTardia"
        class="panel-demo-cu07__resultado"
        :class="
          store.resultadoConfirmacionTardia.pago_estado === 'reembolsado'
            ? 'panel-demo-cu07__resultado--reembolso'
            : 'panel-demo-cu07__resultado--confirmado'
        "
      >
        <div class="panel-demo-cu07__resultado-cabecera">
          <strong class="panel-demo-cu07__resultado-accion">
            {{ etiquetaAccionConfirmacionTardia(store.resultadoConfirmacionTardia.accion) }}
          </strong>
          <div class="panel-demo-cu07__badges">
            <span class="badge-demo">
              Pago: {{ store.resultadoConfirmacionTardia.pago_estado }}
            </span>
            <span class="badge-demo">
              Reserva: {{ etiquetaEstadoReserva(store.resultadoConfirmacionTardia.reserva_estado) }}
            </span>
          </div>
        </div>

        <p
          v-if="store.resultadoConfirmacionTardia.motivo"
          class="panel-demo-cu07__resultado-motivo"
        >
          {{ store.resultadoConfirmacionTardia.motivo }}
        </p>

        <div
          v-if="advertenciaResultadoDemo"
          class="alerta-demo alerta-demo--advertencia"
          role="alert"
        >
          <strong>Aviso operativo</strong>
          <p>{{ advertenciaResultadoDemo }}</p>
        </div>

        <p
          v-if="resultadoDemoYaReflejadoEnReserva"
          class="panel-demo-cu07__nota-sync"
        >
          Este resultado también quedó reflejado en el panel de pago de la reserva activa arriba.
        </p>

        <BoletasEmitidasPanel
          v-else-if="store.resultadoConfirmacionTardia.boletas_emitidas.length > 0"
          :boletas="store.resultadoConfirmacionTardia.boletas_emitidas"
          :evento-nombre="store.eventoActual?.nombre ?? ''"
        />
      </div>
    </section>
  </section>
</template>

<style scoped>
.vista-detalle-publico {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.barra-superior {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.enlace-volver {
  color: var(--color-primario);
  font-weight: 600;
  text-decoration: none;
}

.enlace-volver:hover {
  text-decoration: underline;
}

.tarjeta {
  background-color: var(--color-superficie);
  border: 1px solid var(--color-borde);
  border-radius: var(--radio-base);
  padding: 1.25rem;
}

.estado-mensaje {
  color: var(--color-texto-secundario);
}

.alerta-uniforme {
  background-color: var(--color-error-fondo);
  border-color: #fecaca;
  color: var(--color-error);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.75rem;
}

.alerta-uniforme__titulo {
  margin: 0;
  font-size: 1.25rem;
}

.alerta-uniforme__texto {
  margin: 0;
  font-weight: 500;
}

.resumen-evento__titulo {
  margin: 0 0 0.45rem 0;
  font-size: 1.45rem;
  color: var(--color-primario);
}

.resumen-evento__meta {
  margin: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem 1.25rem;
  color: var(--color-texto-secundario);
  font-size: 0.95rem;
}

.seccion-titulo {
  margin: 0 0 0.9rem 0;
  font-size: 1.15rem;
  color: var(--color-primario);
}

.tabla-contenedor {
  overflow-x: auto;
}

.tabla {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.94rem;
}

.tabla th,
.tabla td {
  text-align: left;
  padding: 0.75rem 0.65rem;
  border-bottom: 1px solid var(--color-borde);
}

.tabla th {
  color: var(--color-texto-secundario);
  font-weight: 600;
  background-color: #f8fafc;
}

.tabla__principal {
  font-weight: 600;
  color: var(--color-primario);
}

.insignia-cupo {
  display: inline-block;
  padding: 0.22rem 0.65rem;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 600;
}

.insignia-cupo--disponible {
  background-color: #dcfce7;
  color: #166534;
}

.insignia-cupo--agotado {
  background-color: #fee2e2;
  color: #991b1b;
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

.boton--compacto {
  padding: 0.35rem 0.75rem;
  font-size: 0.84rem;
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

.enlace-boton {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}

.panel-demo-cu07 {
  border-color: #cbd5e1;
  background-color: #f8fafc;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.panel-demo-cu07__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.panel-demo-cu07__insignia {
  display: inline-block;
  margin-bottom: 0.35rem;
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 700;
  background-color: #fef3c7;
  color: #92400e;
  border: 1px solid #f59e0b;
}

.panel-demo-cu07__titulo {
  margin: 0;
  font-size: 1.05rem;
  color: var(--color-primario);
}

.panel-demo-cu07__descripcion {
  margin: 0.25rem 0 0;
  font-size: 0.88rem;
  color: var(--color-texto-secundario);
}

.panel-demo-cu07__form {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 0.75rem;
}

.campo-demo {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  min-width: 220px;
}

.campo-demo--referencia {
  flex: 1 1 260px;
}

.campo-demo__etiqueta {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--color-texto);
}

.campo-demo__entrada {
  width: 100%;
  padding: 0.48rem 0.65rem;
  border: 1px solid var(--color-borde);
  border-radius: 6px;
  background-color: var(--color-superficie);
  color: var(--color-texto);
  font: inherit;
  font-size: 0.9rem;
}

.panel-demo-cu07__acciones {
  display: flex;
  align-items: center;
}

.alerta-demo {
  border-radius: var(--radio-base);
  padding: 0.75rem 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  font-size: 0.88rem;
}

.alerta-demo p {
  margin: 0;
}

.alerta-demo--error {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}

.alerta-demo--advertencia {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
}

.panel-demo-cu07__resultado {
  border-radius: var(--radio-base);
  padding: 0.9rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  border: 1px solid var(--color-borde);
  background-color: var(--color-superficie);
}

.panel-demo-cu07__resultado--confirmado {
  border-color: #86efac;
  background-color: #f0fdf4;
}

.panel-demo-cu07__resultado--reembolso {
  border-color: #fecaca;
  background-color: #fef2f2;
}

.panel-demo-cu07__resultado-cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.panel-demo-cu07__resultado-accion {
  color: var(--color-primario);
  font-size: 0.96rem;
}

.panel-demo-cu07__badges {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.badge-demo {
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  background-color: #ffffff;
  border: 1px solid var(--color-borde);
  color: var(--color-texto);
  text-transform: uppercase;
}

.panel-demo-cu07__resultado-motivo,
.panel-demo-cu07__nota-sync {
  margin: 0;
  font-size: 0.88rem;
  color: var(--color-texto);
}
</style>
