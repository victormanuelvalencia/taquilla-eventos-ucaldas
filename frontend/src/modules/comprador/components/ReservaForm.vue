<script setup lang="ts">
import { computed, ref, watch } from "vue";

import type {
  CrearReservaPeticion,
  DetalleCampoErrorComprador,
  LocalidadPublicaDto,
} from "../../../api/comprador";
import { formatearCupoDisponible, formatearPrecioCop } from "../store";

const CANTIDADES_RAPIDAS: readonly number[] = [1, 2, 3, 4];

const props = withDefaults(
  defineProps<{
    eventoId: string;
    localidades: LocalidadPublicaDto[];
    localidadPreseleccionadaId?: string;
    procesando?: boolean;
    errorServidor?: string | null;
    erroresCampos?: readonly DetalleCampoErrorComprador[];
    claveExito?: number;
  }>(),
  {
    localidadPreseleccionadaId: "",
    procesando: false,
    errorServidor: null,
    erroresCampos: () => [],
    claveExito: 0,
  },
);

const emit = defineEmits<{
  reservar: [peticion: CrearReservaPeticion];
  limpiarError: [];
}>();

const localidadId = ref("");
const cantidadTexto = ref<string | number>("1");
const documento = ref("");
const correo = ref("");
const celular = ref("");
const errorLocal = ref<string | null>(null);

function resolverLocalidadInicial(
  lista: LocalidadPublicaDto[],
  preferidaId?: string,
): string {
  if (preferidaId && lista.some((loc) => loc.id === preferidaId)) {
    return preferidaId;
  }
  const primeraConCupo = lista.find((loc) => loc.cupo_disponible > 0);
  if (primeraConCupo) {
    return primeraConCupo.id;
  }
  return lista[0]?.id ?? "";
}

watch(
  () => props.localidades,
  (nuevaLista) => {
    if (!nuevaLista.some((loc) => loc.id === localidadId.value)) {
      localidadId.value = resolverLocalidadInicial(nuevaLista, props.localidadPreseleccionadaId);
    }
  },
  { immediate: true },
);

watch(
  () => props.localidadPreseleccionadaId,
  (nuevoId) => {
    if (nuevoId && props.localidades.some((loc) => loc.id === nuevoId)) {
      localidadId.value = nuevoId;
      errorLocal.value = null;
    }
  },
);

watch(
  () => props.claveExito,
  () => {
    cantidadTexto.value = "1";
    errorLocal.value = null;
  },
);

const localidadSeleccionada = computed<LocalidadPublicaDto | null>(
  () => props.localidades.find((loc) => loc.id === localidadId.value) ?? null,
);

const todasLocalidadesAgotadas = computed<boolean>(
  () =>
    props.localidades.length > 0 &&
    props.localidades.every((loc) => loc.cupo_disponible <= 0),
);

const cantidadVistaPrevia = computed<number | null>(() => {
  const limpio = String(cantidadTexto.value ?? "").trim();
  if (!/^\d+$/.test(limpio)) {
    return null;
  }
  const valor = Number(limpio);
  if (!Number.isInteger(valor) || valor < 1 || valor > 4) {
    return null;
  }
  return valor;
});

const subtotalEstimadoCop = computed<number | null>(() => {
  if (!localidadSeleccionada.value || cantidadVistaPrevia.value === null) {
    return null;
  }
  return localidadSeleccionada.value.precio_cop * cantidadVistaPrevia.value;
});

function seleccionarCantidadRapida(valor: number): void {
  if (props.procesando) {
    return;
  }
  errorLocal.value = null;
  cantidadTexto.value = String(valor);
}

function parsearCantidadBasica(valorCrudo: string | number): number | null {
  const limpio = String(valorCrudo ?? "").trim();
  if (!limpio) {
    errorLocal.value = "Debes indicar la cantidad de boletas a reservar (entre 1 y 4).";
    return null;
  }
  if (!/^-?\d+(\.\d+)?$/.test(limpio)) {
    errorLocal.value = "La cantidad de boletas debe ser un número válido.";
    return null;
  }
  const numero = Number(limpio);
  if (!Number.isFinite(numero)) {
    errorLocal.value = "La cantidad de boletas debe ser un número finito.";
    return null;
  }
  return numero;
}

function manejarEnvio(): void {
  if (props.procesando) {
    return;
  }
  errorLocal.value = null;
  emit("limpiarError");

  const idLocalidad = localidadId.value.trim();
  if (!idLocalidad) {
    errorLocal.value = "Debes seleccionar una localidad del evento.";
    return;
  }

  const cantidad = parsearCantidadBasica(cantidadTexto.value);
  if (cantidad === null) {
    return;
  }

  emit("reservar", {
    evento_id: props.eventoId,
    localidad_id: idLocalidad,
    cantidad,
    documento: documento.value,
    correo: correo.value,
    celular: celular.value,
  });
}

function limpiarCampos(): void {
  if (props.procesando) {
    return;
  }
  errorLocal.value = null;
  cantidadTexto.value = "1";
  documento.value = "";
  correo.value = "";
  celular.value = "";
  emit("limpiarError");
}
</script>

<template>
  <section class="tarjeta reserva-seccion" aria-label="Crear reserva temporal sin contraseña">
    <div class="reserva-seccion__cabecera">
      <div>
        <h2 class="seccion-titulo">Reservar boletas sin cuenta ni contraseña</h2>
        <p class="reserva-seccion__subtitulo">
          Aparta entre <strong>1 y 4 boletas</strong> de una sola localidad durante
          <strong>10 minutos</strong> ingresando únicamente tu documento, correo y celular
          (máximo acumulado de 4 boletas por comprador en este evento).
        </p>
      </div>
      <span class="insignia-flujo">Vigencia fija: 10 min</span>
    </div>

    <p v-if="todasLocalidadesAgotadas" class="aviso-agotado" role="note">
      Actualmente todas las localidades del evento figuran con 0 cupos disponibles. Si una reserva
      temporal vence, sus cupos se liberan automáticamente.
    </p>

    <div v-if="errorLocal || errorServidor" class="alerta alerta--error" role="alert">
      <p class="alerta__texto">{{ errorLocal || errorServidor }}</p>
      <ul v-if="!errorLocal && erroresCampos.length > 0" class="alerta__lista">
        <li v-for="(detalle, indice) in erroresCampos" :key="indice">
          <strong>{{ detalle.campo }}:</strong> {{ detalle.mensaje }}
        </li>
      </ul>
    </div>

    <form novalidate class="reserva-form" @submit.prevent="manejarEnvio">
      <div class="reserva-form__fila-seleccion">
        <label class="campo campo--localidad">
          <span class="campo__etiqueta">Localidad (una por reserva)</span>
          <select
            v-model="localidadId"
            class="campo__entrada"
            :disabled="procesando || localidades.length === 0"
          >
            <option v-if="localidades.length === 0" value="">
              -- Sin localidades disponibles --
            </option>
            <option v-for="loc in localidades" :key="loc.id" :value="loc.id">
              {{ loc.nombre }} — {{ formatearPrecioCop(loc.precio_cop) }} ({{
                formatearCupoDisponible(loc.cupo_disponible)
              }})
            </option>
          </select>
        </label>

        <div class="campo campo--cantidad">
          <label class="campo__etiqueta" for="reserva-cantidad-input">
            Cantidad de boletas (1 a 4)
          </label>
          <div class="cantidad-controles">
            <input
              id="reserva-cantidad-input"
              v-model="cantidadTexto"
              type="number"
              min="1"
              max="4"
              step="1"
              inputmode="numeric"
              class="campo__entrada cantidad-controles__input"
              :disabled="procesando"
            />
            <div class="cantidad-controles__rapidos" role="group" aria-label="Selección rápida de cantidad">
              <button
                v-for="opcion in CANTIDADES_RAPIDAS"
                :key="opcion"
                type="button"
                class="boton-chip"
                :class="{ 'boton-chip--activo': cantidadVistaPrevia === opcion }"
                :disabled="procesando"
                @click="seleccionarCantidadRapida(opcion)"
              >
                {{ opcion }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <fieldset class="grupo-comprador" :disabled="procesando">
        <legend class="grupo-comprador__leyenda">
          Identificación del comprador (sin registro ni contraseña)
        </legend>

        <div class="grupo-comprador__grid">
          <label class="campo">
            <span class="campo__etiqueta">Documento de identidad</span>
            <input
              v-model="documento"
              type="text"
              inputmode="numeric"
              autocomplete="off"
              class="campo__entrada"
              placeholder="Ej. 1053800001"
            />
            <span class="campo__ayuda">Solo números, entre 5 y 12 dígitos.</span>
          </label>

          <label class="campo">
            <span class="campo__etiqueta">Correo electrónico</span>
            <input
              v-model="correo"
              type="email"
              autocomplete="email"
              class="campo__entrada"
              placeholder="Ej. carlos@correo.com"
            />
            <span class="campo__ayuda">Para asociar tu reserva y entrega digital.</span>
          </label>

          <label class="campo">
            <span class="campo__etiqueta">Número celular</span>
            <input
              v-model="celular"
              type="tel"
              inputmode="numeric"
              autocomplete="tel"
              class="campo__entrada"
              placeholder="Ej. 3001234567"
            />
            <span class="campo__ayuda">Solo números, entre 7 y 15 dígitos.</span>
          </label>
        </div>
      </fieldset>

      <div class="reserva-form__pie">
        <div class="subtotal-caja" aria-live="polite">
          <span class="subtotal-caja__etiqueta">Monto base estimado:</span>
          <strong v-if="subtotalEstimadoCop !== null" class="subtotal-caja__valor">
            {{ formatearPrecioCop(subtotalEstimadoCop) }}
          </strong>
          <span v-else class="subtotal-caja__pendiente">
            Selecciona localidad y cantidad (1 a 4)
          </span>
        </div>

        <div class="reserva-form__acciones">
          <button
            type="button"
            class="boton boton--secundario"
            :disabled="procesando"
            @click="limpiarCampos"
          >
            Limpiar campos
          </button>
          <button
            type="submit"
            class="boton boton--primario"
            :disabled="procesando || localidades.length === 0"
          >
            {{ procesando ? "Reservando cupos..." : "Apartar boletas por 10 minutos" }}
          </button>
        </div>
      </div>
    </form>
  </section>
</template>

<style scoped>
.tarjeta {
  background-color: var(--color-superficie);
  border: 1px solid var(--color-borde);
  border-radius: var(--radio-base);
  padding: 1.25rem;
}

.reserva-seccion {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.reserva-seccion__cabecera {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.seccion-titulo {
  margin: 0 0 0.3rem 0;
  font-size: 1.15rem;
  color: var(--color-primario);
}

.reserva-seccion__subtitulo {
  margin: 0;
  color: var(--color-texto-secundario);
  font-size: 0.92rem;
  max-width: 72ch;
}

.insignia-flujo {
  display: inline-block;
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  background-color: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1e40af;
  font-size: 0.8rem;
  font-weight: 700;
  white-space: nowrap;
}

.aviso-agotado {
  margin: 0;
  padding: 0.75rem 0.9rem;
  border-radius: 6px;
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  font-size: 0.9rem;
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
  font-weight: 600;
}

.alerta__lista {
  margin: 0.45rem 0 0 1.2rem;
  padding: 0;
  font-size: 0.9rem;
}

.reserva-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.reserva-form__fila-seleccion {
  display: grid;
  grid-template-columns: minmax(240px, 2fr) minmax(220px, 1fr);
  gap: 0.9rem;
}

@media (max-width: 720px) {
  .reserva-form__fila-seleccion {
    grid-template-columns: 1fr;
  }
}

.campo {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.campo__etiqueta {
  font-size: 0.86rem;
  font-weight: 600;
  color: var(--color-texto);
}

.campo__entrada {
  width: 100%;
  padding: 0.52rem 0.65rem;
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

.campo__ayuda {
  font-size: 0.78rem;
  color: var(--color-texto-secundario);
}

.cantidad-controles {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.cantidad-controles__input {
  max-width: 92px;
}

.cantidad-controles__rapidos {
  display: flex;
  gap: 0.35rem;
}

.boton-chip {
  border: 1px solid var(--color-borde);
  border-radius: 6px;
  padding: 0.42rem 0.68rem;
  background-color: #f8fafc;
  color: var(--color-texto);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.boton-chip:hover:not(:disabled) {
  background-color: #e2e8f0;
}

.boton-chip--activo {
  background-color: var(--color-primario);
  border-color: var(--color-primario);
  color: #ffffff;
}

.boton-chip:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.grupo-comprador {
  margin: 0;
  padding: 0.95rem 1rem 1rem 1rem;
  border: 1px solid var(--color-borde);
  border-radius: var(--radio-base);
  background-color: #f8fafc;
}

.grupo-comprador__leyenda {
  padding: 0 0.4rem;
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--color-primario);
}

.grupo-comprador__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0.85rem;
}

.reserva-form__pie {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
  padding-top: 0.35rem;
  border-top: 1px solid var(--color-borde);
}

.subtotal-caja {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.45rem;
}

.subtotal-caja__etiqueta {
  font-size: 0.9rem;
  color: var(--color-texto-secundario);
}

.subtotal-caja__valor {
  font-size: 1.1rem;
  color: var(--color-primario);
}

.subtotal-caja__pendiente {
  font-size: 0.88rem;
  color: var(--color-texto-secundario);
}

.reserva-form__acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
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
