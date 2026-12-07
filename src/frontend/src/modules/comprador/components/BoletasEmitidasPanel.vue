<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";

import type { BoletaEmitidaDto } from "../../../api/comprador";
import {
  construirDataUrlCodigoQr,
  construirNombreArchivoBoletaQr,
  descargarArchivoCodigoQr,
  formatearFechaHoraBogota,
  formatearPorcentajeDescuentoSia,
  formatearPrecioCop,
  normalizarAdvertenciaEmision,
  obtenerExtensionCodigoQr,
} from "../store";

const props = withDefaults(
  defineProps<{
    boletas: BoletaEmitidaDto[];
    eventoNombre?: string;
    localidadNombre?: string;
    porcentajeDescuentoSia?: number;
    advertenciaEmision?: string | null;
  }>(),
  {
    eventoNombre: "",
    localidadNombre: "",
    porcentajeDescuentoSia: 0,
    advertenciaEmision: null,
  },
);

const boletaDescargadaId = ref<string | null>(null);
let temporizadorFeedback: number | null = null;

const advertenciaLimpia = computed<string | null>(() =>
  normalizarAdvertenciaEmision(props.advertenciaEmision),
);

const resumenEventoLocalidad = computed<string>(() => {
  const evento = props.eventoNombre.trim();
  const localidad = props.localidadNombre.trim();
  if (evento && localidad) {
    return `${evento} — ${localidad}`;
  }
  return evento || localidad;
});

function obtenerDataUrl(boleta: BoletaEmitidaDto): string | null {
  return construirDataUrlCodigoQr(boleta);
}

function etiquetaDescuentoBoleta(boleta: BoletaEmitidaDto): string {
  if (boleta.tiene_descuento_sia) {
    const porcentaje = props.porcentajeDescuentoSia;
    if (Number.isFinite(porcentaje) && porcentaje > 0) {
      return `Con descuento SIA (${formatearPorcentajeDescuentoSia(porcentaje)})`;
    }
    return "Con descuento SIA";
  }
  if (boleta.precio_pagado_cop === 0) {
    return "Entrada libre (sin descuento SIA)";
  }
  return "Tarifa general (sin descuento SIA)";
}

function manejarDescargaQr(boleta: BoletaEmitidaDto): void {
  const descargado = descargarArchivoCodigoQr(boleta);
  if (!descargado) {
    return;
  }
  boletaDescargadaId.value = boleta.id;
  if (temporizadorFeedback !== null) {
    window.clearTimeout(temporizadorFeedback);
  }
  temporizadorFeedback = window.setTimeout(() => {
    boletaDescargadaId.value = null;
    temporizadorFeedback = null;
  }, 2500);
}

onBeforeUnmount(() => {
  if (temporizadorFeedback !== null) {
    window.clearTimeout(temporizadorFeedback);
    temporizadorFeedback = null;
  }
});
</script>

<template>
  <section
    v-if="boletas.length > 0 || advertenciaLimpia"
    class="panel-boletas"
    aria-label="Boletas emitidas con código QR"
  >
    <div
      v-if="advertenciaLimpia"
      class="panel-boletas__advertencia"
      role="alert"
      aria-live="assertive"
    >
      <strong class="panel-boletas__advertencia-titulo">
        {{
          boletas.length > 0
            ? "Aviso en el envío por mensajería — tus boletas están listas aquí"
            : "Compra confirmada con aviso en la emisión de boletas"
        }}
      </strong>
      <p class="panel-boletas__advertencia-texto">{{ advertenciaLimpia }}</p>
      <p v-if="boletas.length > 0" class="panel-boletas__advertencia-ayuda">
        Tu compra y tus boletas quedaron confirmadas sin reversión. Descarga y guarda cada código QR
        directamente desde esta pantalla.
      </p>
    </div>

    <template v-if="boletas.length > 0">
      <div class="panel-boletas__encabezado">
        <div>
          <h4 class="panel-boletas__titulo">
            {{
              boletas.length === 1
                ? "1 boleta digital emitida"
                : `${boletas.length} boletas digitales emitidas`
            }}
          </h4>
          <p class="panel-boletas__subtitulo">
            Entrega inmediata sin cuenta ni contraseña. Cada cupo cuenta con un código único no
            consecutivo y su código QR individual listo para descargar.
          </p>
        </div>
        <span class="panel-boletas__insignia-entrega">Listas para descargar</span>
      </div>

      <div class="panel-boletas__grid">
        <article
          v-for="(boleta, indice) in boletas"
          :key="boleta.id"
          class="boleta-card"
        >
          <div class="boleta-card__cuerpo">
            <div class="boleta-card__barra">
              <span class="boleta-card__indice">
                Boleta {{ indice + 1 }} de {{ boletas.length }}
              </span>
              <span
                class="insignia-tarifa"
                :class="
                  boleta.tiene_descuento_sia
                    ? 'insignia-tarifa--sia'
                    : boleta.precio_pagado_cop === 0
                      ? 'insignia-tarifa--gratuita'
                      : 'insignia-tarifa--general'
                "
              >
                {{ etiquetaDescuentoBoleta(boleta) }}
              </span>
            </div>

            <p v-if="resumenEventoLocalidad" class="boleta-card__evento">
              {{ resumenEventoLocalidad }}
            </p>

            <div class="boleta-card__bloque-codigo">
              <span class="boleta-card__etiqueta">Código único verificable</span>
              <code class="boleta-card__codigo">{{ boleta.codigo }}</code>
            </div>

            <dl class="boleta-card__metadatos">
              <div>
                <dt>Valor pagado</dt>
                <dd class="boleta-card__precio">
                  {{ formatearPrecioCop(boleta.precio_pagado_cop) }}
                </dd>
              </div>
              <div>
                <dt>Documento titular</dt>
                <dd>{{ boleta.comprador_documento }}</dd>
              </div>
              <div>
                <dt>Respaldo</dt>
                <dd>
                  {{
                    boleta.pago_id
                      ? "Pago electrónico aprobado"
                      : "Confirmación gratuita (0 COP)"
                  }}
                </dd>
              </div>
              <div>
                <dt>Fecha de emisión</dt>
                <dd>{{ formatearFechaHoraBogota(boleta.emitida_en) }} (America/Bogota)</dd>
              </div>
            </dl>
          </div>

          <div class="boleta-card__qr-columna">
            <div class="boleta-card__qr-marco">
              <img
                v-if="obtenerDataUrl(boleta)"
                class="boleta-card__qr-imagen"
                :src="obtenerDataUrl(boleta) ?? undefined"
                :alt="`Código QR de la boleta ${boleta.codigo}`"
              />
              <span v-else class="boleta-card__qr-vacio">QR no disponible</span>
            </div>

            <button
              type="button"
              class="boton-descargar-qr"
              :class="{ 'boton-descargar-qr--exito': boletaDescargadaId === boleta.id }"
              :disabled="!obtenerDataUrl(boleta)"
              :aria-label="`Descargar código QR de la boleta ${boleta.codigo} en formato .${obtenerExtensionCodigoQr(boleta)}`"
              @click="manejarDescargaQr(boleta)"
            >
              {{
                boletaDescargadaId === boleta.id
                  ? `QR descargado (.${obtenerExtensionCodigoQr(boleta)})`
                  : `Descargar QR (.${obtenerExtensionCodigoQr(boleta)})`
              }}
            </button>

            <span class="boleta-card__archivo" :title="construirNombreArchivoBoletaQr(boleta)">
              {{ construirNombreArchivoBoletaQr(boleta) }}
            </span>
          </div>
        </article>
      </div>
    </template>
  </section>
</template>

<style scoped>
.panel-boletas {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
  margin-top: 0.35rem;
}

.panel-boletas__advertencia {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  padding: 0.85rem 1rem;
  border-radius: var(--radio-base);
  background-color: #fffbeb;
  border: 2px solid #f59e0b;
  color: #92400e;
}

.panel-boletas__advertencia-titulo {
  font-size: 0.92rem;
  font-weight: 700;
}

.panel-boletas__advertencia-texto {
  margin: 0;
  font-size: 0.88rem;
  line-height: 1.45;
}

.panel-boletas__advertencia-ayuda {
  margin: 0;
  font-size: 0.84rem;
  font-weight: 600;
  color: #78350f;
}

.panel-boletas__encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.65rem;
}

.panel-boletas__titulo {
  margin: 0;
  font-size: 1rem;
  color: var(--color-primario);
}

.panel-boletas__subtitulo {
  margin: 0.2rem 0 0;
  font-size: 0.86rem;
  color: var(--color-texto-secundario);
  max-width: 70ch;
}

.panel-boletas__insignia-entrega {
  display: inline-block;
  padding: 0.2rem 0.65rem;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
  background-color: #dcfce7;
  color: #166534;
  border: 1px solid #86efac;
  white-space: nowrap;
}

.panel-boletas__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 0.9rem;
}

@media (max-width: 480px) {
  .panel-boletas__grid {
    grid-template-columns: 1fr;
  }
}

.boleta-card {
  background-color: var(--color-superficie);
  border: 1px solid var(--color-borde);
  border-left: 4px solid var(--color-primario);
  border-radius: var(--radio-base);
  padding: 0.95rem 1rem;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 1rem;
  align-items: center;
}

@media (max-width: 560px) {
  .boleta-card {
    grid-template-columns: 1fr;
  }
}

.boleta-card__cuerpo {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  min-width: 0;
}

.boleta-card__barra {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
}

.boleta-card__indice {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--color-primario);
}

.insignia-tarifa {
  display: inline-block;
  padding: 0.14rem 0.55rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 700;
}

.insignia-tarifa--sia {
  background-color: #dbeafe;
  color: #1e40af;
  border: 1px solid #93c5fd;
}

.insignia-tarifa--gratuita {
  background-color: #dcfce7;
  color: #166534;
  border: 1px solid #86efac;
}

.insignia-tarifa--general {
  background-color: #f1f5f9;
  color: #334155;
  border: 1px solid #cbd5e1;
}

.boleta-card__evento {
  margin: 0;
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--color-texto);
}

.boleta-card__bloque-codigo {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.2rem;
}

.boleta-card__etiqueta {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.02em;
  color: var(--color-texto-secundario);
}

.boleta-card__codigo {
  display: inline-block;
  padding: 0.25rem 0.55rem;
  border-radius: 5px;
  background-color: #f8fafc;
  border: 1px solid #cbd5e1;
  color: var(--color-primario);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.88rem;
  font-weight: 700;
  word-break: break-all;
}

.boleta-card__metadatos {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(120px, 1fr));
  gap: 0.45rem 0.75rem;
}

@media (max-width: 420px) {
  .boleta-card__metadatos {
    grid-template-columns: 1fr;
  }
}

.boleta-card__metadatos dt {
  font-size: 0.73rem;
  font-weight: 600;
  color: var(--color-texto-secundario);
}

.boleta-card__metadatos dd {
  margin: 0.1rem 0 0;
  font-size: 0.84rem;
  color: var(--color-texto);
}

.boleta-card__precio {
  font-weight: 700;
  color: var(--color-primario);
}

.boleta-card__qr-columna {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.45rem;
}

.boleta-card__qr-marco {
  padding: 0.4rem;
  background-color: #ffffff;
  border: 1px solid var(--color-borde);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.boleta-card__qr-imagen {
  width: 132px;
  height: 132px;
  object-fit: contain;
  display: block;
}

.boleta-card__qr-vacio {
  width: 132px;
  height: 132px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-size: 0.78rem;
  color: var(--color-texto-secundario);
}

.boton-descargar-qr {
  width: 100%;
  border: 1px solid var(--color-primario);
  border-radius: 6px;
  padding: 0.42rem 0.65rem;
  background-color: var(--color-primario);
  color: #ffffff;
  font: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.boton-descargar-qr:hover:not(:disabled) {
  background-color: var(--color-primario-claro);
  border-color: var(--color-primario-claro);
}

.boton-descargar-qr--exito {
  background-color: var(--color-exito);
  border-color: var(--color-exito);
}

.boton-descargar-qr:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.boleta-card__archivo {
  max-width: 148px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.72rem;
  color: var(--color-texto-secundario);
}
</style>
