<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { Home, Loader2, Sun, Moon } from "lucide-vue-next";
import type { CognitoUser } from "amazon-cognito-identity-js";
import { useAuthStore } from "@/stores/auth";
import { useThemeStore } from "@/stores/theme";

const auth = useAuthStore();
const theme = useThemeStore();
const router = useRouter();

const email = ref("");
const password = ref("");
const newPassword = ref("");
const error = ref("");
const loading = ref(false);

// When an admin-created user logs in for the first time, Cognito requires a
// new password. We hold the challenge user object while we collect it.
const challengeUser = ref<CognitoUser | null>(null);

// Map Cognito error codes to friendly Spanish messages. With "prevent user
// existence errors" enabled (recommended), wrong email and wrong password both
// surface as NotAuthorizedException, so we never leak which one was wrong.
const ERROR_MESSAGES: Record<string, string> = {
  NotAuthorizedException: "Email o contraseña incorrectos.",
  UserNotFoundException: "Email o contraseña incorrectos.",
  InvalidPasswordException: "La contraseña no cumple los requisitos mínimos.",
  InvalidParameterException: "Revisa los datos introducidos.",
  PasswordResetRequiredException:
    "Debes restablecer la contraseña. Contacta con el administrador.",
  LimitExceededException: "Demasiados intentos. Inténtalo de nuevo más tarde.",
  TooManyRequestsException: "Demasiados intentos. Inténtalo de nuevo más tarde.",
};

function describeError(e: unknown): string {
  const err = e as { code?: string; name?: string; message?: string };
  return ERROR_MESSAGES[err.code ?? err.name ?? ""] ?? err.message ?? "No se pudo acceder.";
}

async function onSubmit() {
  error.value = "";
  loading.value = true;
  try {
    if (challengeUser.value) {
      await auth.setNewPassword(challengeUser.value, newPassword.value);
    } else {
      const needsNewPassword = await auth.login(email.value.trim(), password.value);
      if (needsNewPassword) {
        challengeUser.value = needsNewPassword;
        loading.value = false;
        return; // show the new-password field
      }
    }
    router.replace({ name: "dashboard" });
  } catch (e: unknown) {
    error.value = describeError(e);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="relative flex min-h-full items-center justify-center bg-slate-50 p-4 dark:bg-slate-900">
    <!-- Theme toggle -->
    <button
      type="button"
      class="absolute right-4 top-4 rounded-full p-2 text-slate-500 transition-colors hover:bg-slate-200/60 dark:text-slate-400 dark:hover:bg-slate-800"
      :aria-label="theme.theme === 'dark' ? 'Modo claro' : 'Modo oscuro'"
      @click="theme.toggle()"
    >
      <Sun v-if="theme.theme === 'dark'" class="size-5" />
      <Moon v-else class="size-5" />
    </button>

    <div class="w-full max-w-sm">
      <!-- Brand -->
      <div class="mb-8 flex flex-col items-center gap-3 text-center">
        <span class="flex size-14 items-center justify-center rounded-2xl bg-brand-600 text-white">
          <Home class="size-7" />
        </span>
        <h1 class="text-2xl font-bold text-slate-900 dark:text-slate-100">Family Hub</h1>
        <p class="text-sm text-slate-500 dark:text-slate-400">Accede a tu hogar</p>
      </div>

      <!-- Card -->
      <form
        class="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-800/60"
        @submit.prevent="onSubmit"
      >
        <template v-if="!challengeUser">
          <div>
            <label class="mb-1 block text-sm font-medium text-slate-600 dark:text-slate-300">Email</label>
            <input
              v-model="email"
              type="email"
              required
              autocomplete="email"
              class="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-500/30 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
              placeholder="ejemplo@email.com"
            />
          </div>
          <div>
            <label class="mb-1 block text-sm font-medium text-slate-600 dark:text-slate-300">Contraseña</label>
            <input
              v-model="password"
              type="password"
              required
              autocomplete="current-password"
              class="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-500/30 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
              placeholder="••••••••"
            />
          </div>
        </template>

        <template v-else>
          <p class="text-sm text-slate-500 dark:text-slate-400">
            Es tu primer acceso. Elige una contraseña nueva.
          </p>
          <div>
            <label class="mb-1 block text-sm font-medium text-slate-600 dark:text-slate-300">Nueva contraseña</label>
            <input
              v-model="newPassword"
              type="password"
              required
              autocomplete="new-password"
              class="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-500/30 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
              placeholder="••••••••"
            />
          </div>
        </template>

        <p v-if="error" class="text-sm font-medium text-danger-600 dark:text-danger-400">{{ error }}</p>

        <button
          type="submit"
          :disabled="loading"
          class="flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        >
          <Loader2 v-if="loading" class="size-4 animate-spin" />
          {{ challengeUser ? "Guardar contraseña" : "Entrar" }}
        </button>
      </form>
    </div>
  </div>
</template>
