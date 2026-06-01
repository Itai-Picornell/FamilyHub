<script setup lang="ts">
import { computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Moon, Sun, Home, LogOut } from "lucide-vue-next";
import { useThemeStore } from "@/stores/theme";
import { useAuthStore } from "@/stores/auth";
import SideNav from "@/components/SideNav.vue";
import BottomNav from "@/components/BottomNav.vue";
import ToastHost from "@/components/ToastHost.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";

const theme = useThemeStore();
const auth = useAuthStore();
const route = useRoute();
const router = useRouter();

const pageTitle = computed(() => (route.meta.title as string) ?? "Family Hub");
// Public routes (login) render bare, without the app shell.
const isPublic = computed(() => route.meta.public === true);

function logout() {
  auth.logout();
  router.replace({ name: "login" });
}

onMounted(() => theme.apply());
</script>

<template>
  <!-- Public routes: no chrome, just the page. -->
  <RouterView v-if="isPublic" class="min-h-full" />

  <!-- App shell -->
  <div
    v-else
    class="min-h-full bg-slate-50 text-slate-900 dark:bg-slate-900 dark:text-slate-100 md:flex"
  >
    <!-- Desktop sidebar -->
    <SideNav />

    <!-- Content column -->
    <div class="flex min-h-full flex-1 flex-col">
      <!-- Header -->
      <header
        class="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-slate-50/80 px-4 py-3 backdrop-blur dark:border-slate-800 dark:bg-slate-900/80"
      >
        <div class="flex items-center gap-2">
          <!-- Brand icon only on mobile (desktop has it in the sidebar) -->
          <Home class="size-5 text-brand-500 md:hidden" />
          <h1 class="text-lg font-bold">{{ pageTitle }}</h1>
        </div>

        <div class="flex items-center gap-1">
          <button
            type="button"
            class="rounded-full p-2 text-slate-500 transition-colors hover:bg-slate-200/60 dark:text-slate-400 dark:hover:bg-slate-800"
            :aria-label="theme.theme === 'dark' ? 'Modo claro' : 'Modo oscuro'"
            @click="theme.toggle()"
          >
            <Sun v-if="theme.theme === 'dark'" class="size-5" />
            <Moon v-else class="size-5" />
          </button>
          <button
            type="button"
            class="rounded-full p-2 text-slate-500 transition-colors hover:bg-slate-200/60 dark:text-slate-400 dark:hover:bg-slate-800"
            aria-label="Cerrar sesión"
            @click="logout"
          >
            <LogOut class="size-5" />
          </button>
        </div>
      </header>

      <!-- Content: wide container; each view lays itself out as a responsive
           grid (single column on mobile, multi-column on desktop). -->
      <main class="mx-auto w-full max-w-[1400px] flex-1 p-4 pb-24 md:p-6 md:pb-8">
        <RouterView />
      </main>

      <!-- Mobile bottom nav -->
      <BottomNav />
    </div>
  </div>

  <!-- Global overlays (Teleported to body) -->
  <ToastHost />
  <ConfirmDialog />
</template>
