<script setup lang="ts">
import { computed } from "vue";
import AppCard from "@/components/AppCard.vue";
import BalanceCard from "@/components/BalanceCard.vue";
import StatTile from "@/components/StatTile.vue";
import CategoryDonut from "@/components/CategoryDonut.vue";
import DateChip from "@/components/DateChip.vue";
import { mockDashboard } from "@/data/mock";
import { formatEur, CATEGORY_LABELS, EVENT_TYPE_LABELS } from "@/lib/format";
import { CATEGORY_COLORS } from "@/lib/categories";
import type { ExpenseCategory } from "@/types";

// TODO: replace mockDashboard with a TanStack Query call to pwa-api /dashboard.
const data = mockDashboard;

const categories = computed(() =>
  Object.entries(data.byCategoryCents)
    .map(([key, cents]) => {
      const cat = key as ExpenseCategory;
      return {
        key: cat,
        label: CATEGORY_LABELS[cat] ?? key,
        color: CATEGORY_COLORS[cat] ?? "#94a3b8",
        cents,
        pct: Math.round((cents / data.totalCents) * 100),
      };
    })
    .sort((a, b) => b.cents - a.cents),
);

const donutSegments = computed(() =>
  categories.value.map((c) => ({ label: c.label, value: c.cents, color: c.color })),
);
</script>

<template>
  <div class="space-y-4">
    <!-- Balance hero -->
    <BalanceCard
      label="Gastado en mayo"
      :amount-cents="data.totalCents"
      :previous-cents="data.previousMonthTotalCents"
      :previous-month-label="data.previousMonthLabel"
      :prediction-cents="data.predictionNextMonthCents"
      :prediction-month-label="data.predictionMonthLabel"
      :trend-series="data.spendTrend"
    />

    <!-- KPI strip -->
    <div class="grid grid-cols-3 gap-3">
      <StatTile label="Media diaria" :value="formatEur(data.avgDailyCents)" />
      <StatTile label="Gasto mayor" :value="formatEur(data.topExpenseCents)" />
      <StatTile label="Movimientos" :value="String(data.movementCount)" />
    </div>

    <!-- Categoría (donut) + Eventos -->
    <div class="grid gap-4 lg:grid-cols-3">
      <AppCard title="Gasto por categoría" class="lg:col-span-2">
        <div class="flex flex-col items-center gap-6 sm:flex-row">
          <CategoryDonut
            :segments="donutSegments"
            :center-label="formatEur(data.totalCents)"
            center-sub="total"
          />
          <ul class="w-full flex-1 space-y-2.5">
            <li
              v-for="c in categories"
              :key="c.key"
              class="flex items-center gap-3 text-sm"
            >
              <span class="size-2.5 shrink-0 rounded-full" :style="{ backgroundColor: c.color }" />
              <span class="font-medium text-slate-700 dark:text-slate-200">{{ c.label }}</span>
              <span class="ml-auto tabular-nums text-slate-500 dark:text-slate-400">
                {{ formatEur(c.cents) }}
              </span>
              <span class="w-9 text-right tabular-nums text-slate-400 dark:text-slate-500">
                {{ c.pct }}%
              </span>
            </li>
          </ul>
        </div>
      </AppCard>

      <AppCard title="Próximos eventos">
        <ul class="space-y-4">
          <li v-for="ev in data.upcomingEvents" :key="ev.id" class="flex items-center gap-3">
            <DateChip :date="ev.eventDate" />
            <div class="min-w-0 flex-1">
              <p class="truncate font-medium">{{ ev.title }}</p>
              <p class="text-sm text-slate-500 dark:text-slate-400">
                <span v-if="ev.eventTime">{{ ev.eventTime }} · </span>{{ EVENT_TYPE_LABELS[ev.eventType] }}
              </p>
            </div>
          </li>
        </ul>
      </AppCard>
    </div>
  </div>
</template>
