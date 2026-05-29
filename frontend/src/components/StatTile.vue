<script setup lang="ts">
// Small KPI tile for the dashboard stats strip.
defineProps<{ label: string; value: string }>();
</script>

<template>
  <div
    class="rounded-2xl border border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-800/60"
  >
    <p class="text-[11px] font-medium uppercase tracking-wider text-slate-400 dark:text-slate-500">
      {{ label }}
    </p>
    <p class="mt-1 text-lg font-bold tabular-nums sm:text-xl">{{ value }}</p>
  </div>
</template>
