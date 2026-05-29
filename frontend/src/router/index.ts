import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const routes: RouteRecordRaw[] = [
  { path: "/", redirect: "/dashboard" },
  {
    path: "/login",
    name: "login",
    component: () => import("@/views/LoginView.vue"),
    meta: { title: "Acceder", public: true },
  },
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

// Protect every non-public route. Auth state is restored before mount (main.ts).
router.beforeEach((to) => {
  const auth = useAuthStore();
  if (!to.meta.public && !auth.isAuthenticated) return { name: "login" };
  if (to.name === "login" && auth.isAuthenticated) return { name: "dashboard" };
});
