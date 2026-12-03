<script setup lang="ts">
import { onMounted, watch } from "vue";
import { RouterLink } from "vue-router";

import {
  formatearCupoDisponible,
  formatearPrecioCop,
  useCompradorStore,
} from "../store";

const props = defineProps<{
  eventoId: string;
}>();

const store = useCompradorStore();

async function cargarDetalle(): Promise<void> {
  await store.consultarEventoDetalle(props.eventoId);
}

onMounted(async () => {
  await cargarDetalle();
});

watch(
  () => props.eventoId,
  async () => {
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
        :disabled="store.cargandoDetalle"
        @click="cargarDetalle"
      >
        {{ store.cargandoDetalle ? "Actualizando..." : "Actualizar disponibilidad" }}
      </button>
    </div>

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
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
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
</style>
