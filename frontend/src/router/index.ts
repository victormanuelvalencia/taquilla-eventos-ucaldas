import { defineComponent, h } from "vue";
import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

function crearVistaBase(titulo: string, descripcion: string) {
  return defineComponent({
    name: "VistaBaseMarcador",
    setup() {
      return () =>
        h(
          "section",
          {
            style: {
              backgroundColor: "var(--color-superficie)",
              border: "1px solid var(--color-borde)",
              borderRadius: "var(--radio-base)",
              padding: "1.5rem",
            },
          },
          [
            h("h1", { style: { marginTop: "0", fontSize: "1.35rem" } }, titulo),
            h("p", { style: { marginBottom: "0", color: "var(--color-texto-secundario)" } }, descripcion),
          ],
        );
    },
  });
}

const routes: RouteRecordRaw[] = [
  {
    path: "/",
    redirect: { name: "organizador-eventos" },
  },
  {
    path: "/organizador",
    name: "organizador-eventos",
    component: crearVistaBase(
      "Módulo Web Organizador",
      "Andamiaje base inicializado. La gestión de eventos en borrador y localidades se integrará en CU-01-T08.",
    ),
  },
  {
    path: "/cartelera",
    name: "comprador-cartelera",
    component: crearVistaBase(
      "Cartelera Pública",
      "El módulo web de comprador se habilitará en CU-03.",
    ),
  },
  {
    path: "/:pathMatch(.*)*",
    name: "no-encontrado",
    component: crearVistaBase(
      "Página no encontrada",
      "La ruta solicitada no existe en la aplicación.",
    ),
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
});

export default router;
