<script setup lang="ts">
import { computed } from "vue";
import type { ExpenseCategory } from "@/types";
import { CATEGORY_ICONS } from "@/lib/categories";

const props = defineProps<{ category: ExpenseCategory }>();

const icon = computed(() => CATEGORY_ICONS[props.category] ?? CATEGORY_ICONS.otros);
</script>

<template>
  <!-- Neutral monochrome icon — sober, banking style. Category color lives in
       the chart/legend, not in list icons. -->
  <span
    class="flex size-10 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-500 dark:bg-slate-700/60 dark:text-slate-300"
  >
    <component :is="icon" class="size-5" :stroke-width="1.75" />
  </span>
</template>
