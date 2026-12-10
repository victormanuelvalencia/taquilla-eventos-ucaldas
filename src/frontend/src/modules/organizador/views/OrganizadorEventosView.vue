<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";

import type { EventoDto, LocalidadPeticion } from "../../../api/organizador";
import LocalidadForm from "../components/LocalidadForm.vue";
import {
  construirFechaHoraBogotaIso,
  etiquetaEstadoEvento,
  formatearFechaHoraBogota,
  formatearPrecioCop,
  useOrganizadorStore,
} from "../store";

const store = useOrganizadorStore();

const nombre = ref("");
const fecha = ref("");
const hora = ref("");
const lugar = ref("");
const localidadesIniciales = ref<LocalidadPeticion[]>([]);
const claveReinicioLocalidad = ref(0);
const errorFormulario = ref<string | null>(null);
const eventoPorCancelar = ref<EventoDto | null>(null);

onMounted(async () => {
  store.limpiarMensajes();
  await store.cargarOrganizadores();
  if (store.hayOrganizadorSeleccionado) {
    await store.cargarEventosPropios();
  }
});

async function manejarCambioOrganizador(eventoDom: Event): Promise<void> {
  errorFormulario.value = null;
  eventoPorCancelar.value = null;
  const selector = eventoDom.target as HTMLSelectElement;
  await store.seleccionarOrganizador(selector.value);
}

function agregarLocalidadInicial(localidad: LocalidadPeticion): void {
  errorFormulario.value = null;
  store.limpiarMensajes();
  localidadesIniciales.value.push(localidad);
  claveReinicioLocalidad.value += 1;
}

function quitarLocalidadInicial(indice: number): void {
  localidadesIniciales.value.splice(indice, 1);
}

function limpiarFormularioEvento(): void {
  nombre.value = "";
  fecha.value = "";
  hora.value = "";
  lugar.value = "";
  localidadesIniciales.value = [];
  claveReinicioLocalidad.value += 1;
}

async function manejarRegistroEvento(): Promise<void> {
  errorFormulario.value = null;
  store.limpiarMensajes();

  if (!store.hayOrganizadorSeleccionado) {
    errorFormulario.value = "Debes seleccionar primero un organizador registrado.";
    return;
  }

  if (!fecha.value.trim() || !hora.value.trim()) {
    errorFormulario.value = "La fecha y la hora de inicio son obligatorias.";
    return;
  }

  const creado = await store.registrarEvento({
    nombre: nombre.value,
    fecha_hora_inicio: construirFechaHoraBogotaIso(fecha.value, hora.value),
    lugar: lugar.value,
    localidades: localidadesIniciales.value.map((item) => ({ ...item })),
  });

  if (creado !== null) {
    limpiarFormularioEvento();
  }
}

async function manejarPublicarEvento(eventoId: string): Promise<void> {
  errorFormulario.value = null;
  eventoPorCancelar.value = null;
  await store.publicarEvento(eventoId);
}

function solicitarConfirmacionCancelacion(evento: EventoDto): void {
  if (evento.estado === "cancelado") {
    return;
  }
  errorFormulario.value = null;
  eventoPorCancelar.value = evento;
}

function descartarConfirmacionCancelacion(): void {
  eventoPorCancelar.value = null;
}

async function confirmarCancelacionEvento(): Promise<void> {
  if (!eventoPorCancelar.value) {
    return;
  }
  const objetivoId = eventoPorCancelar.value.id;
  errorFormulario.value = null;
  await store.cancelarEvento(objetivoId);
  eventoPorCancelar.value = null;
}
</script>

<template>
  <section class="vista-organizador">
    <header class="cabecera">
      <div>
        <h1 class="cabecera__titulo">Módulo de Organizador</h1>
        <p class="cabecera__descripcion">
          Selecciona tu perfil registrado para consultar tus eventos propios, registrar nuevos
          eventos en borrador, publicarlos en cartelera o cancelarlos con compensación automática
          (horarios en America/Bogota y precios en COP).
        </p>
      </div>
    </header>

    <section class="tarjeta" aria-label="Selección de perfil de organizador">
      <div class="perfil-selector">
        <label class="campo perfil-selector__campo">
          <span class="campo__etiqueta">Perfil de organizador registrado</span>
          <select
            class="campo__entrada"
            :value="store.organizadorSeleccionadoId"
            :disabled="store.cargandoOrganizadores"
            @change="manejarCambioOrganizador"
          >
            <option value="">-- Selecciona un organizador --</option>
            <option v-for="org in store.organizadores" :key="org.id" :value="org.id">
              {{ org.nombre }} ({{ org.correo }})
            </option>
          </select>
        </label>

        <div v-if="store.organizadorActual" class="perfil-activo">
          <span class="perfil-activo__etiqueta">Organizador activo:</span>
          <strong>{{ store.organizadorActual.nombre }}</strong>
          <span class="perfil-activo__correo">{{ store.organizadorActual.correo }}</span>
        </div>
      </div>
    </section>

    <div
      v-if="errorFormulario || store.error"
      class="alerta alerta--error"
      role="alert"
    >
      <p class="alerta__texto">{{ errorFormulario || store.error }}</p>
      <ul v-if="!errorFormulario && store.erroresCampos.length > 0" class="alerta__lista">
        <li v-for="(detalle, indice) in store.erroresCampos" :key="indice">
          <strong>{{ detalle.campo }}:</strong> {{ detalle.mensaje }}
        </li>
      </ul>
    </div>

    <div v-if="store.mensajeExito" class="alerta alerta--exito" role="status">
      <p class="alerta__texto">{{ store.mensajeExito }}</p>
    </div>

    <section
      v-if="store.ultimaCancelacion"
      class="tarjeta resumen-compensacion"
      aria-label="Resumen de cancelación y compensaciones"
    >
      <div class="resumen-compensacion__cabecera">
        <div>
          <h2 class="bloque-encabezado__titulo">
            Resumen de cancelación: {{ store.ultimaCancelacion.evento.nombre }}
          </h2>
          <p class="resumen-compensacion__subtitulo">
            Estado actual:
            <strong>{{ etiquetaEstadoEvento(store.ultimaCancelacion.evento.estado) }}</strong>
          </p>
        </div>
        <button
          type="button"
          class="boton boton--secundario boton--compacto"
          @click="store.limpiarResumenCancelacion()"
        >
          Ocultar resumen
        </button>
      </div>

      <dl class="resumen-compensacion__metricas">
        <div class="metrica-compensacion">
          <dt class="metrica-compensacion__etiqueta">Reservas anuladas</dt>
          <dd class="metrica-compensacion__valor">
            {{ store.ultimaCancelacion.reservas_anuladas }}
          </dd>
        </div>
        <div class="metrica-compensacion">
          <dt class="metrica-compensacion__etiqueta">Reembolsos exitosos</dt>
          <dd class="metrica-compensacion__valor">
            {{ store.ultimaCancelacion.reembolsos_exitosos }}
          </dd>
        </div>
        <div
          class="metrica-compensacion"
          :class="{
            'metrica-compensacion--alerta': store.ultimaCancelacion.reembolsos_fallidos > 0,
          }"
        >
          <dt class="metrica-compensacion__etiqueta">Reembolsos fallidos (en bitácora)</dt>
          <dd class="metrica-compensacion__valor">
            {{ store.ultimaCancelacion.reembolsos_fallidos }}
          </dd>
        </div>
        <div class="metrica-compensacion">
          <dt class="metrica-compensacion__etiqueta">Notificaciones enviadas</dt>
          <dd class="metrica-compensacion__valor">
            {{ store.ultimaCancelacion.notificaciones_enviadas }}
          </dd>
        </div>
        <div
          class="metrica-compensacion"
          :class="{
            'metrica-compensacion--alerta': store.ultimaCancelacion.notificaciones_fallidas > 0,
          }"
        >
          <dt class="metrica-compensacion__etiqueta">Notificaciones fallidas</dt>
          <dd class="metrica-compensacion__valor">
            {{ store.ultimaCancelacion.notificaciones_fallidas }}
          </dd>
        </div>
      </dl>

      <div
        v-if="store.ultimaCancelacion.advertencias.length > 0"
        class="advertencias-compensacion"
        role="alert"
      >
        <p class="advertencias-compensacion__titulo">
          Advertencias registradas en bitácora (cancelación y anulaciones conservadas):
        </p>
        <ul class="advertencias-compensacion__lista">
          <li
            v-for="(advertencia, indice) in store.ultimaCancelacion.advertencias"
            :key="indice"
          >
            {{ advertencia }}
          </li>
        </ul>
      </div>
    </section>

    <p v-if="!store.hayOrganizadorSeleccionado" class="tarjeta aviso-inicial">
      Selecciona un perfil de organizador registrado para consultar sus eventos propios y crear
      nuevos borradores.
    </p>

    <template v-else>
      <section class="tarjeta" aria-label="Eventos propios del organizador">
        <div class="bloque-encabezado">
          <h2 class="bloque-encabezado__titulo">Mis eventos registrados</h2>
          <button
            type="button"
            class="boton boton--secundario"
            :disabled="store.cargandoEventos"
            @click="store.cargarEventosPropios()"
          >
            {{ store.cargandoEventos ? "Actualizando..." : "Actualizar listado" }}
          </button>
        </div>

        <p v-if="store.cargandoEventos" class="estado-vacio">
          Cargando eventos del organizador...
        </p>

        <p v-else-if="store.eventos.length === 0" class="estado-vacio">
          Este organizador aún no tiene eventos registrados.
        </p>

        <div v-else class="tabla-contenedor">
          <table class="tabla">
            <thead>
              <tr>
                <th>Nombre del evento</th>
                <th>Inicio (America/Bogota)</th>
                <th>Lugar</th>
                <th>Estado</th>
                <th>Localidades</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="evento in store.eventos" :key="evento.id">
                <td class="tabla__principal">{{ evento.nombre }}</td>
                <td>{{ formatearFechaHoraBogota(evento.fecha_hora_inicio) }}</td>
                <td>{{ evento.lugar }}</td>
                <td>
                  <span class="insignia" :class="`insignia--${evento.estado}`">
                    {{ etiquetaEstadoEvento(evento.estado) }}
                  </span>
                </td>
                <td>
                  {{
                    evento.localidades.length === 0
                      ? "Sin localidades"
                      : `${evento.localidades.length} localidad(es)`
                  }}
                </td>
                <td class="tabla__acciones">
                  <RouterLink
                    class="enlace-accion"
                    :to="{
                      name: 'organizador-evento-detalle',
                      params: { eventoId: evento.id },
                    }"
                  >
                    Ver detalle
                  </RouterLink>
                  <button
                    type="button"
                    class="boton boton--publicar boton--compacto"
                    :disabled="evento.estado !== 'borrador' || store.procesando"
                    :title="
                      evento.estado === 'publicado'
                        ? 'Este evento ya se encuentra publicado en cartelera'
                        : evento.estado === 'cancelado'
                          ? 'Un evento cancelado no puede publicarse'
                          : 'Publicar evento en cartelera'
                    "
                    @click="manejarPublicarEvento(evento.id)"
                  >
                    {{
                      store.publicandoEventoId === evento.id
                        ? "Publicando..."
                        : "Publicar en cartelera"
                    }}
                  </button>
                  <button
                    type="button"
                    class="boton boton--peligro-suave boton--compacto"
                    :disabled="evento.estado === 'cancelado' || store.procesando"
                    :title="
                      evento.estado === 'cancelado'
                        ? 'Este evento ya se encuentra en estado cancelado'
                        : 'Cancelar evento'
                    "
                    @click="solicitarConfirmacionCancelacion(evento)"
                  >
                    {{
                      store.cancelandoEventoId === evento.id
                        ? "Cancelando..."
                        : evento.estado === "cancelado"
                          ? "Cancelado"
                          : "Cancelar evento"
                    }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div
          v-if="eventoPorCancelar"
          class="dialogo-confirmacion"
          role="alertdialog"
          aria-labelledby="titulo-confirmar-cancelacion-lista"
        >
          <h3 id="titulo-confirmar-cancelacion-lista" class="dialogo-confirmacion__titulo">
            ¿Confirmas la cancelación definitiva de «{{ eventoPorCancelar.nombre }}»?
          </h3>
          <p v-if="eventoPorCancelar.estado === 'publicado'" class="dialogo-confirmacion__texto">
            El evento pasará a estado terminal <strong>Cancelado</strong>, se retirará de inmediato
            de la cartelera pública, se anularán sus reservas activas, se reembolsarán los pagos
            aprobados por su pasarela original y se notificará a los compradores afectados.
          </p>
          <p v-else class="dialogo-confirmacion__texto">
            El borrador pasará a estado terminal <strong>Cancelado</strong> de forma irreversible y
            no podrá editarse ni publicarse.
          </p>
          <div class="dialogo-confirmacion__acciones">
            <button
              type="button"
              class="boton boton--peligro"
              :disabled="store.procesando"
              @click="confirmarCancelacionEvento"
            >
              {{
                store.cancelandoEventoId === eventoPorCancelar.id
                  ? "Cancelando evento..."
                  : "Confirmar cancelación definitiva"
              }}
            </button>
            <button
              type="button"
              class="boton boton--secundario"
              :disabled="store.procesando"
              @click="descartarConfirmacionCancelacion"
            >
              No cancelar
            </button>
          </div>
        </div>
      </section>

      <section class="tarjeta" aria-label="Registrar nuevo evento en borrador">
        <h2 class="bloque-encabezado__titulo">Registrar nuevo evento en borrador</h2>
        <p class="ayuda">
          Puedes registrar un borrador con 0, 1 o varias localidades. Si deseas incluir
          localidades desde el inicio, pulsa «Añadir localidad al borrador» por cada una antes de
          guardar el evento.
        </p>

        <form novalidate class="evento-form" @submit.prevent="manejarRegistroEvento">
          <div class="evento-form__grid">
            <label class="campo campo--ancho">
              <span class="campo__etiqueta">Nombre del evento</span>
              <input
                v-model="nombre"
                type="text"
                class="campo__entrada"
                placeholder="Ej. Festival de Música Andina"
                :disabled="store.procesando"
              />
            </label>

            <label class="campo">
              <span class="campo__etiqueta">Fecha de inicio (America/Bogota)</span>
              <input
                v-model="fecha"
                type="date"
                class="campo__entrada"
                :disabled="store.procesando"
              />
            </label>

            <label class="campo">
              <span class="campo__etiqueta">Hora de inicio (America/Bogota)</span>
              <input
                v-model="hora"
                type="time"
                class="campo__entrada"
                :disabled="store.procesando"
              />
            </label>

            <label class="campo campo--ancho">
              <span class="campo__etiqueta">Lugar o escenario</span>
              <input
                v-model="lugar"
                type="text"
                class="campo__entrada"
                placeholder="Ej. Teatro 8 de Junio"
                :disabled="store.procesando"
              />
            </label>
          </div>

          <div class="localidades-iniciales">
            <LocalidadForm
              titulo="Localidades iniciales (opcional)"
              texto-guardar="Añadir localidad al borrador"
              :deshabilitado="store.procesando"
              :clave-reinicio="claveReinicioLocalidad"
              @guardar="agregarLocalidadInicial"
            />

            <div v-if="localidadesIniciales.length > 0" class="borrador-localidades">
              <h3 class="borrador-localidades__titulo">
                Localidades preparadas ({{ localidadesIniciales.length }})
              </h3>
              <ul class="borrador-localidades__lista">
                <li
                  v-for="(loc, indice) in localidadesIniciales"
                  :key="`${loc.nombre}-${indice}`"
                  class="borrador-localidades__item"
                >
                  <span>
                    <strong>{{ loc.nombre || "(Sin nombre)" }}</strong> — Aforo:
                    {{ loc.aforo }} — Precio: {{ formatearPrecioCop(loc.precio_cop) }}
                  </span>
                  <button
                    type="button"
                    class="boton boton--peligro-suave"
                    :disabled="store.procesando"
                    @click="quitarLocalidadInicial(indice)"
                  >
                    Quitar
                  </button>
                </li>
              </ul>
            </div>
          </div>

          <div class="evento-form__acciones">
            <button
              type="submit"
              class="boton boton--primario"
              :disabled="store.procesando"
            >
              {{ store.procesando ? "Registrando..." : "Registrar evento en borrador" }}
            </button>
          </div>
        </form>
      </section>
    </template>
  </section>
</template>

<style scoped>
.vista-organizador {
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

.perfil-selector {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
}

.perfil-selector__campo {
  flex: 1 1 320px;
}

.perfil-activo {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  padding: 0.65rem 0.9rem;
  border-radius: 6px;
  background-color: #f8fafc;
  border: 1px solid var(--color-borde);
  font-size: 0.9rem;
}

.perfil-activo__etiqueta {
  font-size: 0.78rem;
  color: var(--color-texto-secundario);
}

.perfil-activo__correo {
  color: var(--color-texto-secundario);
  font-size: 0.85rem;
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

.aviso-inicial {
  margin: 0;
  color: var(--color-texto-secundario);
}

.bloque-encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.9rem;
}

.bloque-encabezado__titulo {
  margin: 0;
  font-size: 1.15rem;
  color: var(--color-primario);
}

.ayuda {
  margin: 0.35rem 0 1rem 0;
  color: var(--color-texto-secundario);
  font-size: 0.92rem;
}

.estado-vacio {
  margin: 0;
  color: var(--color-texto-secundario);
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

.insignia {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  font-size: 0.8rem;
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

.enlace-accion {
  color: var(--color-primario);
  font-weight: 600;
  text-decoration: none;
}

.enlace-accion:hover {
  text-decoration: underline;
}

.tabla__acciones {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.65rem;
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

.localidades-iniciales {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.borrador-localidades {
  border: 1px dashed var(--color-borde);
  border-radius: var(--radio-base);
  padding: 0.85rem 1rem;
}

.borrador-localidades__titulo {
  margin: 0 0 0.5rem 0;
  font-size: 0.95rem;
  color: var(--color-texto);
}

.borrador-localidades__lista {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.borrador-localidades__item {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.92rem;
}

.evento-form__acciones {
  display: flex;
  justify-content: flex-end;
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

.boton--compacto {
  padding: 0.35rem 0.7rem;
  font-size: 0.85rem;
}

.boton--publicar {
  background-color: var(--color-exito);
  color: #ffffff;
}

.boton--publicar:hover:not(:disabled) {
  background-color: #166534;
}

.boton--peligro {
  background-color: var(--color-error);
  color: #ffffff;
}

.boton--peligro:hover:not(:disabled) {
  background-color: #991b1b;
}

.boton--peligro-suave {
  background-color: var(--color-error-fondo);
  border-color: #fecaca;
  color: var(--color-error);
  padding: 0.3rem 0.65rem;
  font-size: 0.85rem;
}

.boton--peligro-suave:hover:not(:disabled) {
  background-color: #fee2e2;
}

.dialogo-confirmacion {
  margin-top: 1rem;
  padding: 1rem 1.1rem;
  border-radius: var(--radio-base);
  background-color: var(--color-error-fondo);
  border: 1px solid #fca5a5;
}

.dialogo-confirmacion__titulo {
  margin: 0 0 0.4rem 0;
  font-size: 1rem;
  color: var(--color-error);
}

.dialogo-confirmacion__texto {
  margin: 0 0 0.85rem 0;
  font-size: 0.92rem;
  color: var(--color-texto);
}

.dialogo-confirmacion__acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.resumen-compensacion {
  border-left: 4px solid var(--color-primario);
}

.resumen-compensacion__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.9rem;
}

.resumen-compensacion__subtitulo {
  margin: 0.2rem 0 0 0;
  font-size: 0.88rem;
  color: var(--color-texto-secundario);
}

.resumen-compensacion__metricas {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 0.75rem;
}

.metrica-compensacion {
  padding: 0.75rem 0.85rem;
  border-radius: 6px;
  background-color: #f8fafc;
  border: 1px solid var(--color-borde);
}

.metrica-compensacion--alerta {
  background-color: #fffbeb;
  border-color: #fcd34d;
}

.metrica-compensacion__etiqueta {
  font-size: 0.82rem;
  color: var(--color-texto-secundario);
  margin-bottom: 0.25rem;
}

.metrica-compensacion__valor {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 700;
  color: var(--color-primario);
}

.metrica-compensacion--alerta .metrica-compensacion__valor {
  color: #92400e;
}

.advertencias-compensacion {
  margin-top: 1rem;
  padding: 0.85rem 1rem;
  border-radius: 6px;
  background-color: #fffbeb;
  border: 1px solid #fcd34d;
  color: #92400e;
  font-size: 0.9rem;
}

.advertencias-compensacion__titulo {
  margin: 0 0 0.4rem 0;
  font-weight: 600;
}

.advertencias-compensacion__lista {
  margin: 0;
  padding-left: 1.25rem;
}
</style>
