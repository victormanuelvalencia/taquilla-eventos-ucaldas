<script setup lang="ts">
import { ref, watch } from "vue";

import type { LocalidadPeticion } from "../../../api/organizador";

const props = withDefaults(
  defineProps<{
    titulo?: string;
    textoGuardar?: string;
    valorInicial?: LocalidadPeticion | null;
    deshabilitado?: boolean;
    permitirCancelar?: boolean;
    claveReinicio?: number;
  }>(),
  {
    titulo: "Localidad",
    textoGuardar: "Guardar localidad",
    valorInicial: null,
    deshabilitado: false,
    permitirCancelar: false,
    claveReinicio: 0,
  },
);

const emit = defineEmits<{
  guardar: [payload: LocalidadPeticion];
  cancelar: [];
}>();

const nombre = ref("");
const aforoTexto = ref("");
const precioCopTexto = ref("");
const errorLocal = ref<string | null>(null);

function cargarDesdeInicial(inicial: LocalidadPeticion | null): void {
  errorLocal.value = null;
  if (!inicial) {
    nombre.value = "";
    aforoTexto.value = "";
    precioCopTexto.value = "";
    return;
  }
  nombre.value = inicial.nombre;
  aforoTexto.value = String(inicial.aforo);
  precioCopTexto.value = String(inicial.precio_cop);
}

watch(
  () => props.valorInicial,
  (nuevoValor) => {
    cargarDesdeInicial(nuevoValor);
  },
  { immediate: true },
);

watch(
  () => props.claveReinicio,
  () => {
    if (!props.valorInicial) {
      cargarDesdeInicial(null);
    }
  },
);

function parsearNumeroBasico(textoCrudo: string, etiqueta: string): number | null {
  const limpio = textoCrudo.trim();
  if (!limpio) {
    errorLocal.value = `El campo ${etiqueta} es obligatorio.`;
    return null;
  }
  if (!/^-?\d+(\.\d+)?$/.test(limpio)) {
    errorLocal.value = `El campo ${etiqueta} debe ser un número válido.`;
    return null;
  }
  const numero = Number(limpio);
  if (!Number.isFinite(numero)) {
    errorLocal.value = `El campo ${etiqueta} debe ser un número finito.`;
    return null;
  }
  return numero;
}

function manejarEnvio(): void {
  if (props.deshabilitado) {
    return;
  }
  errorLocal.value = null;

  const aforo = parsearNumeroBasico(aforoTexto.value, "aforo");
  if (aforo === null) {
    return;
  }

  const precioCop = parsearNumeroBasico(precioCopTexto.value, "precio en COP");
  if (precioCop === null) {
    return;
  }

  emit("guardar", {
    nombre: nombre.value,
    aforo,
    precio_cop: precioCop,
  });
}

function manejarCancelar(): void {
  errorLocal.value = null;
  emit("cancelar");
}
</script>

<template>
  <div class="localidad-form" role="region" :aria-label="titulo">
    <h3 class="localidad-form__titulo">{{ titulo }}</h3>

    <p v-if="errorLocal" class="localidad-form__error" role="alert">
      {{ errorLocal }}
    </p>

    <div class="localidad-form__grid">
      <label class="campo">
        <span class="campo__etiqueta">Nombre de la localidad</span>
        <input
          v-model="nombre"
          type="text"
          class="campo__entrada"
          placeholder="Ej. Platea, Balcón, Entrada libre"
          :disabled="deshabilitado"
          @keydown.enter.prevent="manejarEnvio"
        />
      </label>

      <label class="campo">
        <span class="campo__etiqueta">Aforo (cupos)</span>
        <input
          v-model="aforoTexto"
          type="text"
          inputmode="numeric"
          class="campo__entrada"
          placeholder="Ej. 120"
          :disabled="deshabilitado"
          @keydown.enter.prevent="manejarEnvio"
        />
      </label>

      <label class="campo">
        <span class="campo__etiqueta">Precio en COP (0 si es gratuito)</span>
        <input
          v-model="precioCopTexto"
          type="text"
          inputmode="numeric"
          class="campo__entrada"
          placeholder="Ej. 45000"
          :disabled="deshabilitado"
          @keydown.enter.prevent="manejarEnvio"
        />
      </label>
    </div>

    <div class="localidad-form__acciones">
      <button
        type="button"
        class="boton boton--primario"
        :disabled="deshabilitado"
        @click="manejarEnvio"
      >
        {{ textoGuardar }}
      </button>

      <button
        v-if="permitirCancelar"
        type="button"
        class="boton boton--secundario"
        :disabled="deshabilitado"
        @click="manejarCancelar"
      >
        Cancelar
      </button>
    </div>
  </div>
</template>

<style scoped>
.localidad-form {
  background-color: #f8fafc;
  border: 1px solid var(--color-borde);
  border-radius: var(--radio-base);
  padding: 1rem;
}

.localidad-form__titulo {
  margin: 0 0 0.75rem 0;
  font-size: 1rem;
  color: var(--color-primario);
}

.localidad-form__error {
  margin: 0 0 0.75rem 0;
  padding: 0.6rem 0.75rem;
  border-radius: 6px;
  background-color: var(--color-error-fondo);
  border: 1px solid #fecaca;
  color: var(--color-error);
  font-size: 0.9rem;
}

.localidad-form__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.75rem;
}

.campo {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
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

.localidad-form__acciones {
  margin-top: 0.85rem;
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.boton {
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 0.5rem 0.9rem;
  font: inherit;
  font-size: 0.9rem;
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
