<script setup lang="ts">
import { computed } from "vue";
import { TrendingUp } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import { formatEur, CATEGORY_LABELS } from "@/lib/format";
import { CATEGORY_COLORS } from "@/lib/categories";
import type { ExpenseCategory } from "@/types";

const props = defineProps<{
  monthLabel: string;
  totalCents: number;
  byCategoryCents: Record<string, number>;
}>();

const rows = computed(() => {
  const entries = Object.entries(props.byCategoryCents ?? {})
    .map(([key, cents]) => {
      const cat = key as ExpenseCategory;
      return {
        key: cat,
        label: CATEGORY_LABELS[cat] ?? key,
        color: CATEGORY_COLORS[cat] ?? "#94a3b8",
        cents,
      };
    })
    .sort((a, b) => b.cents - a.cents);
  const max = entries.length ? entries[0].cents : 0;
  return entries.map((e) => ({ ...e, pct: max ? Math.round((e.cents / max) * 100) : 0 }));
});
</script>

<template>
  <AppCard>
    <div class="mb-4 flex items-center justify-between">
      <div class="flex items-center gap-2">
        <span
          class="flex size-8 items-center justify-center rounded-lg bg-brand-500/10 text-brand-600 dark:bg-brand-500/15 dark:text-brand-400"
        >
          <TrendingUp class="size-4" />
        </span>
        <div>
          <h3 class="font-semibold capitalize leading-tight">Previsión {{ monthLabel }}</h3>
          <p class="text-xs text-slate-400 dark:text-slate-500">media de tus últimos meses</p>
        </div>
      </div>
      <span class="text-lg font-bold tabular-nums">{{ formatEur(totalCents) }}</span>
    </div>

    <ul v-if="rows.length" class="grid gap-x-8 gap-y-3 sm:grid-cols-2">
      <li v-for="r in rows" :key="r.key">
        <div class="mb-1 flex items-center justify-between text-sm">
          <span class="font-medium text-slate-700 dark:text-slate-200">{{ r.label }}</span>
          <span class="tabular-nums text-slate-500 dark:text-slate-400">{{ formatEur(r.cents) }}</span>
        </div>
        <div class="h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700/60">
          <div
            class="h-full rounded-full transition-all"
            :style="{ width: r.pct + '%', backgroundColor: r.color }"
          />
        </div>
      </li>
    </ul>
    <p v-else class="py-4 text-center text-sm text-slate-500 dark:text-slate-400">
      Necesito un par de meses de gastos para hacer una previsión.
    </p>
  </AppCard>
</template>
