<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";

import {
  extraerFechaYHoraBogota,
  formatearFechaHoraBogota,
  useCompradorStore,
} from "../store";

const store = useCompradorStore();
const route = useRoute();

const fechaFijar = ref("");
const horaFijar = ref("");
const minutosAvance = ref<number>(10);
const errorLocal = ref<string | null>(null);

const eventoIdActivo = computed<string | undefined>(() => {
  if (route.name === "comprador-evento-detalle" && typeof route.params.eventoId === "string") {
    return route.params.eventoId;
  }
  return undefined;
});

watch(
  () => store.relojDemo,
  (nuevoEstado) => {
    if (!nuevoEstado) {
      return;
    }
    const partes = extraerFechaYHoraBogota(nuevoEstado.fecha_hora_bogota);
    if (partes.fecha && partes.hora) {
      fechaFijar.value = partes.fecha;
      horaFijar.value = partes.hora;
    }
  },
  { immediate: true },
);

onMounted(async () => {
  await store.verificarRelojDemo();
});

async function manejarFijar(): Promise<void> {
  errorLocal.value = null;
  if (!fechaFijar.value.trim() || !horaFijar.value.trim()) {
    errorLocal.value = "Debes indicar fecha y hora para fijar el reloj simulado.";
    return;
  }
  const isoBogota = `${fechaFijar.value.trim()}T${horaFijar.value.trim()}:00-05:00`;
  await store.fijarRelojDemo(isoBogota, eventoIdActivo.value);
}

async function manejarAvanzar(minutos: number): Promise<void> {
  errorLocal.value = null;
  if (!Number.isInteger(minutos) || minutos <= 0) {
    errorLocal.value = "Los minutos a avanzar deben ser un número entero positivo.";
    return;
  }
  await store.avanzarRelojDemo(minutos, eventoIdActivo.value);
}

async function manejarRestablecer(): Promise<void> {
  errorLocal.value = null;
  await store.restablecerRelojDemo(eventoIdActivo.value);
}
</script>

<template>
  <aside
    v-if="store.relojDemoDisponible && store.relojDemo"
    class="reloj-demo"
    aria-label="Panel de reloj controlable para demostración"
  >
    <div class="reloj-demo__cabecera">
      <div class="reloj-demo__estado">
        <span class="reloj-demo__insignia">
          {{ store.relojDemo.fijado ? "Reloj simulado fijado" : "Reloj en tiempo real" }}
        </span>
        <strong class="reloj-demo__hora">
          {{ formatearFechaHoraBogota(store.relojDemo.fecha_hora_bogota) }} (America/Bogota)
        </strong>
      </div>

      <button
        type="button"
        class="boton-demo boton-demo--secundario"
        :disabled="store.procesandoReloj"
        @click="manejarRestablecer"
      >
        Restablecer hora real
      </button>
    </div>

    <div class="reloj-demo__controles">
      <div class="reloj-demo__rapidos" aria-label="Avance rápido en minutos">
        <span class="reloj-demo__etiqueta">Avance rápido:</span>
        <button
          v-for="salto in [1, 5, 9, 10]"
          :key="salto"
          type="button"
          class="boton-demo"
          :disabled="store.procesandoReloj"
          @click="manejarAvanzar(salto)"
        >
          +{{ salto }} min
        </button>
      </div>

      <form class="reloj-demo__grupo" @submit.prevent="manejarAvanzar(minutosAvance)">
        <label class="reloj-demo__campo-inline">
          <span class="reloj-demo__etiqueta">Minutos:</span>
          <input
            v-model.number="minutosAvance"
            type="number"
            min="1"
            step="1"
            class="reloj-demo__entrada reloj-demo__entrada--numero"
            :disabled="store.procesandoReloj"
          />
        </label>
        <button type="submit" class="boton-demo" :disabled="store.procesandoReloj">
          Avanzar
        </button>
      </form>

      <form class="reloj-demo__grupo" @submit.prevent="manejarFijar">
        <label class="reloj-demo__campo-inline">
          <span class="reloj-demo__etiqueta">Fijar (Bogotá):</span>
          <input
            v-model="fechaFijar"
            type="date"
            class="reloj-demo__entrada"
            :disabled="store.procesandoReloj"
          />
          <input
            v-model="horaFijar"
            type="time"
            class="reloj-demo__entrada"
            :disabled="store.procesandoReloj"
          />
        </label>
        <button type="submit" class="boton-demo boton-demo--primario" :disabled="store.procesandoReloj">
          Fijar hora
        </button>
      </form>
    </div>

    <p v-if="errorLocal || store.errorReloj" class="reloj-demo__error" role="alert">
      {{ errorLocal || store.errorReloj }}
    </p>
  </aside>
</template>

<style scoped>
.reloj-demo {
  margin-bottom: 1.25rem;
  padding: 0.9rem 1rem;
  border-radius: var(--radio-base);
  background-color: #fffbeb;
  border: 1px solid #fcd34d;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.reloj-demo__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.reloj-demo__estado {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
}

.reloj-demo__insignia {
  display: inline-block;
  padding: 0.18rem 0.55rem;
  border-radius: 999px;
  background-color: #fef3c7;
  border: 1px solid #f59e0b;
  color: #92400e;
  font-size: 0.78rem;
  font-weight: 700;
}

.reloj-demo__hora {
  color: var(--color-primario);
  font-size: 0.95rem;
}

.reloj-demo__controles {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.85rem 1.25rem;
}

.reloj-demo__rapidos,
.reloj-demo__grupo {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
}

.reloj-demo__campo-inline {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem;
}

.reloj-demo__etiqueta {
  font-size: 0.82rem;
  font-weight: 600;
  color: #78350f;
}

.reloj-demo__entrada {
  padding: 0.32rem 0.5rem;
  border: 1px solid #d97706;
  border-radius: 6px;
  background-color: #ffffff;
  color: var(--color-texto);
  font: inherit;
  font-size: 0.85rem;
}

.reloj-demo__entrada--numero {
  width: 76px;
}

.boton-demo {
  border: 1px solid #d97706;
  border-radius: 6px;
  padding: 0.34rem 0.65rem;
  background-color: #ffffff;
  color: #92400e;
  font: inherit;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.boton-demo:hover:not(:disabled) {
  background-color: #fef3c7;
}

.boton-demo:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.boton-demo--primario {
  background-color: var(--color-primario);
  border-color: var(--color-primario);
  color: #ffffff;
}

.boton-demo--primario:hover:not(:disabled) {
  background-color: var(--color-primario-claro);
}

.boton-demo--secundario {
  border-color: var(--color-borde);
  color: var(--color-texto);
}

.reloj-demo__error {
  margin: 0;
  color: var(--color-error);
  font-size: 0.85rem;
  font-weight: 600;
}
</style>
