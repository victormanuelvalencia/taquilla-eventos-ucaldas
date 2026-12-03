import { defineComponent, h } from "vue";
import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

import CarteleraView from "../modules/comprador/views/CarteleraView.vue";
import EventoPublicoDetalleView from "../modules/comprador/views/EventoPublicoDetalleView.vue";
import EventoDetalleView from "../modules/organizador/views/EventoDetalleView.vue";
import OrganizadorEventosView from "../modules/organizador/views/OrganizadorEventosView.vue";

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
    component: OrganizadorEventosView,
  },
  {
    path: "/organizador/eventos/:eventoId",
    name: "organizador-evento-detalle",
    component: EventoDetalleView,
    props: true,
  },
  {
    path: "/cartelera",
    name: "comprador-cartelera",
    component: CarteleraView,
    meta: { mostrarRelojDemo: true },
  },
  {
    path: "/cartelera/:eventoId",
    name: "comprador-evento-detalle",
    component: EventoPublicoDetalleView,
    props: true,
    meta: { mostrarRelojDemo: true },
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
