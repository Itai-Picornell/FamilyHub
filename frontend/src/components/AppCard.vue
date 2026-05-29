<script setup lang="ts">
// Reusable neutral surface card. Theme via Tailwind dark: variants.
defineProps<{ title?: string }>();
</script>

<template>
  <section
    class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-800/60"
  >
    <h2
      v-if="title"
      class="mb-4 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400"
    >
      {{ title }}
    </h2>
    <slot />
  </section>
</template>
