import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/", redirect: "/dashboard" },
  {
    path: "/dashboard",
    name: "dashboard",
    component: () => import("@/views/DashboardView.vue"),
    meta: { title: "Inicio" },
  },
  {
    path: "/gastos",
    name: "expenses",
    component: () => import("@/views/ExpensesView.vue"),
    meta: { title: "Gastos" },
  },
  {
    path: "/calendario",
    name: "calendar",
    component: () => import("@/views/CalendarView.vue"),
    meta: { title: "Calendario" },
  },
  {
    path: "/compra",
    name: "shopping",
    component: () => import("@/views/ShoppingView.vue"),
    meta: { title: "Compra" },
  },
  {
    path: "/notas",
    name: "notes",
    component: () => import("@/views/NotesView.vue"),
    meta: { title: "Notas" },
  },
];

export const router = createRouter({
  history: createWebHistory(),
  routes,
});
