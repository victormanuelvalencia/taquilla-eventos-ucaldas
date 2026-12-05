<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";

import type { EventoDto, LocalidadDto, LocalidadPeticion } from "../../../api/organizador";
import LocalidadForm from "../components/LocalidadForm.vue";
import {
  construirFechaHoraBogotaIso,
  etiquetaEstadoEvento,
  extraerFechaYHoraBogota,
  formatearFechaHoraBogota,
  formatearPrecioCop,
  useOrganizadorStore,
} from "../store";

const props = defineProps<{
  eventoId: string;
}>();

const store = useOrganizadorStore();

const nombre = ref("");
const fecha = ref("");
const hora = ref("");
const lugar = ref("");
const errorLocal = ref<string | null>(null);
const localidadEnEdicion = ref<LocalidadDto | null>(null);
const claveReinicioAgregar = ref(0);

const mensajeBloqueoEdicion = computed<string | null>(() => {
  const estado = store.eventoActual?.estado;
  if (estado === "publicado") {
    return "Este evento ya está publicado en cartelera: sus datos generales y sus localidades son inmutables y no admite una nueva publicación.";
  }
  if (estado === "cancelado") {
    return "Este evento está cancelado: no puede publicarse en cartelera ni permite editar sus datos generales o localidades.";
  }
  return null;
});

function sincronizarCamposDesdeEvento(evento: EventoDto | null): void {
  if (!evento) {
    nombre.value = "";
    fecha.value = "";
    hora.value = "";
    lugar.value = "";
    localidadEnEdicion.value = null;
    return;
  }

  nombre.value = evento.nombre;
  const partes = extraerFechaYHoraBogota(evento.fecha_hora_inicio);
  fecha.value = partes.fecha;
  hora.value = partes.hora;
  lugar.value = evento.lugar;

  if (
    evento.estado !== "borrador" ||
    (localidadEnEdicion.value &&
      !evento.localidades.some((loc) => loc.id === localidadEnEdicion.value?.id))
  ) {
    localidadEnEdicion.value = null;
  }
}

async function cargarDetalle(): Promise<void> {
  errorLocal.value = null;
  localidadEnEdicion.value = null;
  if (!store.hayOrganizadorSeleccionado) {
    return;
  }
  await store.consultarEventoDetalle(props.eventoId);
}

onMounted(async () => {
  store.limpiarMensajes();
  if (store.organizadores.length === 0) {
    await store.cargarOrganizadores();
  }
  await cargarDetalle();
});

watch(
  () => props.eventoId,
  async () => {
    store.limpiarMensajes();
    await cargarDetalle();
  },
);

watch(
  () => store.eventoActual,
  (nuevoEvento) => {
    sincronizarCamposDesdeEvento(nuevoEvento);
  },
  { immediate: true },
);

async function manejarCambioOrganizador(eventoDom: Event): Promise<void> {
  errorLocal.value = null;
  localidadEnEdicion.value = null;
  const selector = eventoDom.target as HTMLSelectElement;
  await store.seleccionarOrganizador(selector.value);
  await cargarDetalle();
}

async function manejarGuardarBorrador(): Promise<void> {
  if (!store.eventoActual || !store.eventoActualEsBorrador) {
    return;
  }
  errorLocal.value = null;
  store.limpiarMensajes();

  if (!fecha.value.trim() || !hora.value.trim()) {
    errorLocal.value = "La fecha y la hora de inicio son obligatorias.";
    return;
  }

  await store.editarEventoBorrador(store.eventoActual.id, {
    nombre: nombre.value,
    fecha_hora_inicio: construirFechaHoraBogotaIso(fecha.value, hora.value),
    lugar: lugar.value,
  });
}

async function manejarPublicarEvento(): Promise<void> {
  if (!store.eventoActual || !store.eventoActualEsBorrador) {
    return;
  }
  errorLocal.value = null;
  const publicado = await store.publicarEvento(store.eventoActual.id);
  if (publicado !== null) {
    localidadEnEdicion.value = null;
  }
}

async function manejarAgregarLocalidad(peticion: LocalidadPeticion): Promise<void> {
  if (!store.eventoActual || !store.eventoActualEsBorrador) {
    return;
  }
  errorLocal.value = null;
  const actualizado = await store.agregarLocalidad(store.eventoActual.id, peticion);
  if (actualizado !== null) {
    claveReinicioAgregar.value += 1;
  }
}

function iniciarEdicionLocalidad(localidad: LocalidadDto): void {
  if (!store.eventoActualEsBorrador) {
    return;
  }
  errorLocal.value = null;
  store.limpiarMensajes();
  localidadEnEdicion.value = localidad;
}

function cancelarEdicionLocalidad(): void {
  errorLocal.value = null;
  localidadEnEdicion.value = null;
}

async function manejarActualizarLocalidad(peticion: LocalidadPeticion): Promise<void> {
  if (!store.eventoActual || !localidadEnEdicion.value || !store.eventoActualEsBorrador) {
    return;
  }
  errorLocal.value = null;
  const actualizado = await store.actualizarLocalidad(
    store.eventoActual.id,
    localidadEnEdicion.value.id,
    peticion,
  );
  if (actualizado !== null) {
    localidadEnEdicion.value = null;
  }
}

async function manejarEliminarLocalidad(localidadId: string): Promise<void> {
  if (!store.eventoActual || !store.eventoActualEsBorrador) {
    return;
  }
  errorLocal.value = null;
  const actualizado = await store.eliminarLocalidad(store.eventoActual.id, localidadId);
  if (actualizado !== null && localidadEnEdicion.value?.id === localidadId) {
    localidadEnEdicion.value = null;
  }
}
</script>

<template>
  <section class="detalle-vista">
    <div class="barra-superior">
      <RouterLink class="enlace-volver" to="/organizador">
        &larr; Volver a mis eventos
      </RouterLink>

      <label class="selector-compacto">
        <span class="selector-compacto__etiqueta">Organizador activo:</span>
        <select
          class="campo__entrada selector-compacto__control"
          :value="store.organizadorSeleccionadoId"
          :disabled="store.cargandoOrganizadores"
          @change="manejarCambioOrganizador"
        >
          <option value="">-- Selecciona un organizador --</option>
          <option v-for="org in store.organizadores" :key="org.id" :value="org.id">
            {{ org.nombre }}
          </option>
        </select>
      </label>
    </div>

    <div
      v-if="errorLocal || store.error"
      class="alerta alerta--error"
      role="alert"
    >
      <p class="alerta__texto">{{ errorLocal || store.error }}</p>
      <ul v-if="!errorLocal && store.erroresCampos.length > 0" class="alerta__lista">
        <li v-for="(detalle, indice) in store.erroresCampos" :key="indice">
          <strong>{{ detalle.campo }}:</strong> {{ detalle.mensaje }}
        </li>
      </ul>
    </div>

    <div v-if="store.mensajeExito" class="alerta alerta--exito" role="status">
      <p class="alerta__texto">{{ store.mensajeExito }}</p>
    </div>

    <p v-if="!store.hayOrganizadorSeleccionado" class="tarjeta estado-mensaje">
      Selecciona un perfil de organizador registrado para consultar este evento.
    </p>

    <p v-else-if="store.cargandoDetalle" class="tarjeta estado-mensaje">
      Cargando detalle del evento...
    </p>

    <template v-else-if="store.eventoActual">
      <section class="tarjeta resumen-evento">
        <div class="resumen-evento__cabecera">
          <div>
            <h1 class="resumen-evento__titulo">{{ store.eventoActual.nombre }}</h1>
            <p class="resumen-evento__meta">
              {{ formatearFechaHoraBogota(store.eventoActual.fecha_hora_inicio) }} (America/Bogota)
              &bull; {{ store.eventoActual.lugar }}
            </p>
          </div>
          <span class="insignia" :class="`insignia--${store.eventoActual.estado}`">
            {{ etiquetaEstadoEvento(store.eventoActual.estado) }}
          </span>
        </div>

        <div class="resumen-evento__publicacion">
          <p v-if="store.eventoActualEsBorrador" class="resumen-evento__ayuda">
            Al publicar este borrador pasará a estado <strong>Publicado</strong> en cartelera y sus
            datos generales y localidades quedarán bloqueados frente a cambios posteriores.
          </p>
          <p v-else-if="mensajeBloqueoEdicion" class="aviso-inmutable" role="note">
            {{ mensajeBloqueoEdicion }}
          </p>

          <div class="resumen-evento__acciones">
            <button
              type="button"
              class="boton boton--publicar"
              :disabled="!store.eventoActualEsBorrador || store.procesando"
              @click="manejarPublicarEvento"
            >
              {{
                store.publicandoEventoId === store.eventoActual.id
                  ? "Publicando..."
                  : "Publicar en cartelera"
              }}
            </button>
          </div>
        </div>
      </section>

      <section class="tarjeta" aria-label="Datos generales del evento">
        <h2 class="seccion-titulo">Datos generales del evento</h2>

        <form novalidate class="evento-form" @submit.prevent="manejarGuardarBorrador">
          <div class="evento-form__grid">
            <label class="campo campo--ancho">
              <span class="campo__etiqueta">Nombre del evento</span>
              <input
                v-model="nombre"
                type="text"
                class="campo__entrada"
                :disabled="!store.eventoActualEsBorrador || store.procesando"
              />
            </label>

            <label class="campo">
              <span class="campo__etiqueta">Fecha de inicio (America/Bogota)</span>
              <input
                v-model="fecha"
                type="date"
                class="campo__entrada"
                :disabled="!store.eventoActualEsBorrador || store.procesando"
              />
            </label>

            <label class="campo">
              <span class="campo__etiqueta">Hora de inicio (America/Bogota)</span>
              <input
                v-model="hora"
                type="time"
                class="campo__entrada"
                :disabled="!store.eventoActualEsBorrador || store.procesando"
              />
            </label>

            <label class="campo campo--ancho">
              <span class="campo__etiqueta">Lugar o escenario</span>
              <input
                v-model="lugar"
                type="text"
                class="campo__entrada"
                :disabled="!store.eventoActualEsBorrador || store.procesando"
              />
            </label>
          </div>

          <div class="evento-form__acciones">
            <button
              type="submit"
              class="boton boton--primario"
              :disabled="!store.eventoActualEsBorrador || store.procesando"
            >
              {{ store.procesando ? "Guardando..." : "Guardar cambios del borrador" }}
            </button>
          </div>
        </form>
      </section>

      <section class="tarjeta" aria-label="Localidades del evento">
        <h2 class="seccion-titulo">
          Localidades ({{ store.eventoActual.localidades.length }})
        </h2>

        <p v-if="store.eventoActual.localidades.length === 0" class="estado-mensaje">
          Este evento aún no tiene localidades registradas.
        </p>

        <div v-else class="tabla-contenedor">
          <table class="tabla">
            <thead>
              <tr>
                <th>Localidad</th>
                <th>Aforo</th>
                <th>Precio (COP)</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="loc in store.eventoActual.localidades" :key="loc.id">
                <td class="tabla__principal">{{ loc.nombre }}</td>
                <td>{{ loc.aforo }}</td>
                <td>{{ formatearPrecioCop(loc.precio_cop) }}</td>
                <td class="tabla__acciones">
                  <button
                    type="button"
                    class="boton boton--secundario boton--compacto"
                    :disabled="!store.eventoActualEsBorrador || store.procesando"
                    @click="iniciarEdicionLocalidad(loc)"
                  >
                    Editar
                  </button>
                  <button
                    type="button"
                    class="boton boton--peligro-suave boton--compacto"
                    :disabled="!store.eventoActualEsBorrador || store.procesando"
                    @click="manejarEliminarLocalidad(loc.id)"
                  >
                    Eliminar
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="localidadEnEdicion" class="bloque-formulario-localidad">
          <LocalidadForm
            :titulo="`Editar localidad: ${localidadEnEdicion.nombre}`"
            texto-guardar="Actualizar localidad"
            :valor-inicial="{
              nombre: localidadEnEdicion.nombre,
              aforo: localidadEnEdicion.aforo,
              precio_cop: localidadEnEdicion.precio_cop,
            }"
            :permitir-cancelar="true"
            :deshabilitado="!store.eventoActualEsBorrador || store.procesando"
            @guardar="manejarActualizarLocalidad"
            @cancelar="cancelarEdicionLocalidad"
          />
        </div>

        <div class="bloque-formulario-localidad">
          <LocalidadForm
            titulo="Agregar nueva localidad"
            texto-guardar="Agregar localidad"
            :deshabilitado="!store.eventoActualEsBorrador || store.procesando"
            :clave-reinicio="claveReinicioAgregar"
            @guardar="manejarAgregarLocalidad"
          />
        </div>
      </section>
    </template>
  </section>
</template>

<style scoped>
.detalle-vista {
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

.selector-compacto {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.selector-compacto__etiqueta {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--color-texto-secundario);
}

.selector-compacto__control {
  width: auto;
  min-width: 230px;
}

.tarjeta {
  background-color: var(--color-superficie);
  border: 1px solid var(--color-borde);
  border-radius: var(--radio-base);
  padding: 1.25rem;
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

.alerta--exito {
  background-color: var(--color-exito-fondo);
  border-color: #bbf7d0;
  color: var(--color-exito);
}

.alerta__texto {
  margin: 0;
  font-weight: 500;
}

.alerta__lista {
  margin: 0.5rem 0 0 1.25rem;
  padding: 0;
}

.estado-mensaje {
  margin: 0;
  color: var(--color-texto-secundario);
}

.resumen-evento__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.resumen-evento__titulo {
  margin: 0 0 0.25rem 0;
  font-size: 1.4rem;
  color: var(--color-primario);
}

.resumen-evento__meta {
  margin: 0;
  color: var(--color-texto-secundario);
  font-size: 0.95rem;
}

.insignia {
  display: inline-block;
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 600;
}

.insignia--borrador {
  background-color: #fef3c7;
  color: #92400e;
}

.insignia--publicado {
  background-color: #dcfce7;
  color: #166534;
}

.insignia--cancelado {
  background-color: #fee2e2;
  color: #991b1b;
}

.aviso-inmutable {
  margin: 0;
  padding: 0.75rem 0.9rem;
  border-radius: 6px;
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  font-size: 0.92rem;
  flex: 1 1 320px;
}

.resumen-evento__publicacion {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid var(--color-borde);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
}

.resumen-evento__ayuda {
  margin: 0;
  color: var(--color-texto-secundario);
  font-size: 0.92rem;
  flex: 1 1 320px;
}

.resumen-evento__acciones {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.seccion-titulo {
  margin: 0 0 0.9rem 0;
  font-size: 1.15rem;
  color: var(--color-primario);
}

.evento-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.evento-form__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0.85rem;
}

.campo {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.campo--ancho {
  grid-column: span 2;
}

@media (max-width: 640px) {
  .campo--ancho {
    grid-column: span 1;
  }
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

.campo__entrada:disabled {
  background-color: #e2e8f0;
  color: var(--color-texto-secundario);
  cursor: not-allowed;
}

.evento-form__acciones {
  display: flex;
  justify-content: flex-end;
}

.tabla-contenedor {
  overflow-x: auto;
}

.tabla {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.92rem;
}

.tabla th,
.tabla td {
  text-align: left;
  padding: 0.7rem 0.65rem;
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

.tabla__acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.bloque-formulario-localidad {
  margin-top: 1rem;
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
  padding: 0.35rem 0.7rem;
  font-size: 0.85rem;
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

.boton--publicar {
  background-color: var(--color-exito);
  color: #ffffff;
}

.boton--publicar:hover:not(:disabled) {
  background-color: #166534;
}

.boton--peligro-suave {
  background-color: var(--color-error-fondo);
  border-color: #fecaca;
  color: var(--color-error);
}
</style>
