<script setup lang="ts">
import { onMounted } from "vue";
import { RouterLink } from "vue-router";

import {
  formatearCupoDisponible,
  formatearPrecioCop,
  useCompradorStore,
} from "../store";

const store = useCompradorStore();

onMounted(async () => {
  await store.cargarCartelera();
});

async function manejarAplicarFiltros(): Promise<void> {
  await store.cargarCartelera();
}

async function manejarLimpiarFiltros(): Promise<void> {
  await store.limpiarFiltrosYRecargar();
}
</script>

<template>
  <section class="vista-cartelera">
    <header class="cabecera">
      <div>
        <h1 class="cabecera__titulo">Cartelera Cultural UCaldas</h1>
        <p class="cabecera__descripcion">
          Consulta los eventos publicados vigentes, sus localidades, tarifas en COP y cupos
          disponibles sin necesidad de cuenta ni contraseña (horarios en America/Bogota).
        </p>
      </div>
    </header>

    <section class="tarjeta" aria-label="Filtros de cartelera pública">
      <form class="filtros-form" @submit.prevent="manejarAplicarFiltros">
        <label class="campo campo--busqueda">
          <span class="campo__etiqueta">Buscar evento por nombre</span>
          <input
            v-model="store.busqueda"
            type="search"
            class="campo__entrada"
            placeholder="Ej. andina, sinfónico, jazz..."
            :disabled="store.cargandoCartelera"
          />
        </label>

        <label class="campo">
          <span class="campo__etiqueta">Filtrar por fecha (America/Bogota)</span>
          <input
            v-model="store.fechaFiltro"
            type="date"
            class="campo__entrada"
            :disabled="store.cargandoCartelera"
            @change="manejarAplicarFiltros"
          />
        </label>

        <div class="filtros-form__acciones">
          <button
            type="submit"
            class="boton boton--primario"
            :disabled="store.cargandoCartelera"
          >
            {{ store.cargandoCartelera ? "Buscando..." : "Buscar" }}
          </button>
          <button
            type="button"
            class="boton boton--secundario"
            :disabled="store.cargandoCartelera"
            @click="manejarLimpiarFiltros"
          >
            Limpiar
          </button>
        </div>
      </form>
    </section>

    <div v-if="store.errorCartelera" class="alerta alerta--error" role="alert">
      <p class="alerta__texto">{{ store.errorCartelera }}</p>
    </div>

    <section v-if="store.cargandoCartelera" class="tarjeta estado-mensaje">
      Cargando eventos disponibles en cartelera...
    </section>

    <section
      v-else-if="!store.errorCartelera && store.eventos.length === 0"
      class="tarjeta estado-vacio"
    >
      <h2 class="estado-vacio__titulo">No hay eventos disponibles</h2>
      <p class="estado-vacio__texto">
        No se encontraron eventos publicados vigentes para los criterios seleccionados.
      </p>
      <button
        v-if="store.busqueda.trim() || store.fechaFiltro.trim()"
        type="button"
        class="boton boton--secundario"
        @click="manejarLimpiarFiltros"
      >
        Ver toda la cartelera
      </button>
    </section>

    <div v-else class="cartelera-lista">
      <article
        v-for="evento in store.eventos"
        :key="evento.id"
        class="tarjeta evento-tarjeta"
      >
        <div class="evento-tarjeta__cabecera">
          <div>
            <h2 class="evento-tarjeta__titulo">{{ evento.nombre }}</h2>
            <p class="evento-tarjeta__meta">
              <span><strong>Fecha:</strong> {{ evento.fecha }}</span>
              <span><strong>Hora de inicio:</strong> {{ evento.hora_inicio }}</span>
              <span><strong>Lugar:</strong> {{ evento.lugar }}</span>
            </p>
          </div>

          <RouterLink
            class="boton boton--primario enlace-detalle"
            :to="{ name: 'comprador-evento-detalle', params: { eventoId: evento.id } }"
          >
            Ver disponibilidad
          </RouterLink>
        </div>

        <ul class="localidades-lista" aria-label="Localidades del evento">
          <li
            v-for="loc in evento.localidades"
            :key="loc.id"
            class="localidad-item"
          >
            <div class="localidad-item__info">
              <strong class="localidad-item__nombre">{{ loc.nombre }}</strong>
              <span class="localidad-item__precio">{{ formatearPrecioCop(loc.precio_cop) }}</span>
            </div>
            <span
              class="insignia-cupo"
              :class="loc.cupo_disponible === 0 ? 'insignia-cupo--agotado' : 'insignia-cupo--disponible'"
            >
              {{ formatearCupoDisponible(loc.cupo_disponible) }}
            </span>
          </li>
        </ul>
      </article>
    </div>
  </section>
</template>

<style scoped>
.vista-cartelera {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.cabecera__titulo {
  margin: 0 0 0.25rem 0;
  font-size: 1.5rem;
  color: var(--color-primario);
}

.cabecera__descripcion {
  margin: 0;
  color: var(--color-texto-secundario);
}

.tarjeta {
  background-color: var(--color-superficie);
  border: 1px solid var(--color-borde);
  border-radius: var(--radio-base);
  padding: 1.25rem;
}

.filtros-form {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 0.9rem;
}

.campo {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  min-width: 200px;
}

.campo--busqueda {
  flex: 1 1 280px;
}

.campo__etiqueta {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--color-texto);
}

.campo__entrada {
  width: 100%;
  padding: 0.5rem 0.65rem;
  border: 1px solid var(--color-borde);
  border-radius: 6px;
  font: inherit;
  background-color: var(--color-superficie);
  color: var(--color-texto);
}

.filtros-form__acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.alerta {
  padding: 0.85rem 1rem;
  border-radius: var(--radio-base);
  border: 1px solid transparent;
}

.alerta--error {
  background-color: var(--color-error-fondo);
  border-color: #fecaca;
  color: var(--color-error);
}

.alerta__texto {
  margin: 0;
  font-weight: 500;
}

.estado-mensaje {
  color: var(--color-texto-secundario);
}

.estado-vacio {
  text-align: center;
  padding: 2rem 1.25rem;
}

.estado-vacio__titulo {
  margin: 0 0 0.35rem 0;
  color: var(--color-primario);
  font-size: 1.15rem;
}

.estado-vacio__texto {
  margin: 0 0 1rem 0;
  color: var(--color-texto-secundario);
}

.cartelera-lista {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.evento-tarjeta {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.evento-tarjeta__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.85rem;
}

.evento-tarjeta__titulo {
  margin: 0 0 0.35rem 0;
  font-size: 1.25rem;
  color: var(--color-primario);
}

.evento-tarjeta__meta {
  margin: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem 1.25rem;
  color: var(--color-texto-secundario);
  font-size: 0.92rem;
}

.enlace-detalle {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}

.localidades-lista {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 0.65rem;
}

.localidad-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.7rem 0.85rem;
  border-radius: 6px;
  background-color: #f8fafc;
  border: 1px solid var(--color-borde);
}

.localidad-item__info {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.localidad-item__nombre {
  color: var(--color-primario);
  font-size: 0.95rem;
}

.localidad-item__precio {
  color: var(--color-texto-secundario);
  font-size: 0.88rem;
  font-weight: 500;
}

.insignia-cupo {
  display: inline-block;
  padding: 0.22rem 0.6rem;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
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
</style>
