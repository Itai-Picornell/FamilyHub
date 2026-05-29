<script setup lang="ts">
import { Loader2, TriangleAlert } from "lucide-vue-next";

defineProps<{ loading: boolean; error: boolean }>();
</script>

<template>
  <div v-if="loading" class="flex items-center justify-center py-20 text-slate-400">
    <Loader2 class="size-6 animate-spin" />
  </div>

  <div
    v-else-if="error"
    class="flex flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-400"
  >
    <TriangleAlert class="size-6 text-danger-500" />
    No se pudieron cargar los datos. Inténtalo de nuevo más tarde.
  </div>

  <slot v-else />
</template>
