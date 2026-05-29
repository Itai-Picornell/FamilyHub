<script setup lang="ts">
import { computed } from "vue";
import AppCard from "@/components/AppCard.vue";
import BalanceCard from "@/components/BalanceCard.vue";
import CategoryIcon from "@/components/CategoryIcon.vue";
import { mockExpenses, mockDashboard } from "@/data/mock";
import { formatEur, formatShortDate, CATEGORY_LABELS } from "@/lib/format";

// TODO: replace with TanStack Query → pwa-api /expenses.
const expenses = computed(() =>
  [...mockExpenses].sort((a, b) => b.expenseDate.localeCompare(a.expenseDate)),
);
</script>

<template>
  <div class="space-y-4">
    <BalanceCard
      label="Total mayo"
      :amount-cents="mockDashboard.totalCents"
      :previous-cents="mockDashboard.previousMonthTotalCents"
      :previous-month-label="mockDashboard.previousMonthLabel"
      :prediction-cents="mockDashboard.predictionNextMonthCents"
      :prediction-month-label="mockDashboard.predictionMonthLabel"
      :trend-series="mockDashboard.spendTrend"
    />

    <AppCard title="Movimientos">
      <ul class="grid gap-x-8 sm:grid-cols-2">
        <li
          v-for="e in expenses"
          :key="e.id"
          class="flex items-center gap-3 border-b border-slate-100 py-3 last:border-0 dark:border-slate-800"
        >
          <CategoryIcon :category="e.category" />
          <div class="min-w-0 flex-1">
            <p class="truncate font-medium">{{ e.vendor }}</p>
            <p class="text-sm text-slate-500 dark:text-slate-400">
              {{ CATEGORY_LABELS[e.category] }} · {{ formatShortDate(e.expenseDate) }}
            </p>
          </div>
          <span class="shrink-0 font-semibold tabular-nums text-danger-600 dark:text-danger-400">
            −{{ formatEur(e.amountCents) }}
          </span>
        </li>
      </ul>
    </AppCard>
  </div>
</template>
