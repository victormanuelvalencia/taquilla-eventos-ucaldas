<script setup lang="ts">
import { RouterLink, RouterView, useRoute } from "vue-router";

import DemoRelojBar from "./modules/comprador/components/DemoRelojBar.vue";

const route = useRoute();
</script>

<template>
  <div class="aplicacion">
    <header class="encabezado">
      <div class="encabezado__contenido">
        <div class="marca">
          <span class="marca__titulo">Taquilla Eventos UCaldas</span>
          <span class="marca__subtitulo">Gestión cultural y boletería universitaria</span>
        </div>

        <nav class="navegacion" aria-label="Navegación principal">
          <RouterLink class="navegacion__enlace" to="/organizador">
            Organizador
          </RouterLink>
          <RouterLink class="navegacion__enlace" to="/cartelera">
            Cartelera
          </RouterLink>
        </nav>
      </div>
    </header>

    <main class="principal">
      <DemoRelojBar v-if="route.meta.mostrarRelojDemo" />
      <RouterView />
    </main>

    <footer class="pie">
      <div class="pie__contenido">
        <span>Universidad de Caldas — Sistema de Boletería Cultural</span>
        <span>Precios expresados en COP</span>
      </div>
    </footer>
  </div>
</template>

<style>
:root {
  --color-primario: #0f2942;
  --color-primario-claro: #1b436b;
  --color-acento: #d4a017;
  --color-fondo: #f4f6f9;
  --color-superficie: #ffffff;
  --color-borde: #d5dce4;
  --color-texto: #1e293b;
  --color-texto-secundario: #475569;
  --color-error: #b91c1c;
  --color-error-fondo: #fef2f2;
  --color-exito: #15803d;
  --color-exito-fondo: #f0fdf4;
  --radio-base: 8px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background-color: var(--color-fondo);
  color: var(--color-texto);
  line-height: 1.5;
}
</style>

<style scoped>
.aplicacion {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.encabezado {
  background-color: var(--color-primario);
  color: #ffffff;
  border-bottom: 3px solid var(--color-acento);
}

.encabezado__contenido {
  max-width: 1120px;
  margin: 0 auto;
  padding: 1rem 1.25rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.marca {
  display: flex;
  flex-direction: column;
}

.marca__titulo {
  font-size: 1.2rem;
  font-weight: 700;
  letter-spacing: 0.01em;
}

.marca__subtitulo {
  font-size: 0.85rem;
  color: #cbd5e1;
}

.navegacion {
  display: flex;
  gap: 0.75rem;
}

.navegacion__enlace {
  color: #e2e8f0;
  text-decoration: none;
  padding: 0.45rem 0.9rem;
  border-radius: 6px;
  font-weight: 500;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.navegacion__enlace:hover {
  background-color: var(--color-primario-claro);
  color: #ffffff;
}

.navegacion__enlace.router-link-active {
  background-color: var(--color-acento);
  color: var(--color-primario);
  font-weight: 600;
}

.principal {
  flex: 1;
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 1.5rem 1.25rem;
}

.pie {
  border-top: 1px solid var(--color-borde);
  background-color: var(--color-superficie);
  color: var(--color-texto-secundario);
  font-size: 0.85rem;
}

.pie__contenido {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0.9rem 1.25rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
}
</style>
