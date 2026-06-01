import { createApp } from "vue";
import { createPinia } from "pinia";
import { VueQueryPlugin } from "@tanstack/vue-query";
import App from "./App.vue";
import { router } from "./router";
import { useAuthStore } from "./stores/auth";
import "./assets/main.css";

const app = createApp(App);
app.use(createPinia());
app.use(VueQueryPlugin, {
  queryClientConfig: {
    // Server state is cached aggressively (the dashboard barely changes within
    // a session); writes invalidate the affected keys explicitly.
    defaultOptions: {
      queries: { staleTime: 5 * 60 * 1000, retry: 1 },
      // Surface failed writes so they're not silent (a proper toast comes with
      // the aesthetics pass; an alert is enough to diagnose for now).
      mutations: {
        onError: (err: unknown) => {
          const e = err as { status?: number; message?: string };
          console.error("Mutation failed:", err);
          window.alert(
            `No se pudo completar la acción${e.status ? ` (HTTP ${e.status})` : ""}.` +
              (e.message ? `\n${e.message}` : ""),
          );
        },
      },
    },
  },
});

// Restore any persisted Cognito session before the router guard runs, so the
// first navigation already knows whether the user is authenticated.
await useAuthStore().restore();

app.use(router);
app.mount("#app");
