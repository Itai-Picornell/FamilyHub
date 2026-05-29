<script setup lang="ts">
import { computed } from "vue";

// Calendar-style date block (day number + short month). Far more useful and
// professional for agenda items than a generic clock icon.
const props = defineProps<{ date: string }>(); // ISO YYYY-MM-DD

const d = computed(() => new Date(props.date));
const day = computed(() => d.value.getDate());
const month = computed(() =>
  new Intl.DateTimeFormat("es-ES", { month: "short" }).format(d.value).replace(".", ""),
);
</script>

<template>
  <div
    class="flex size-12 shrink-0 flex-col items-center justify-center rounded-xl border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-800"
  >
    <span class="text-lg font-bold leading-none tabular-nums text-slate-800 dark:text-slate-100">
      {{ day }}
    </span>
    <span class="mt-0.5 text-[10px] font-semibold uppercase leading-none text-brand-600 dark:text-brand-400">
      {{ month }}
    </span>
  </div>
</template>
