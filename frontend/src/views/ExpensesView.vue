<script setup lang="ts">
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import BalanceCard from "@/components/BalanceCard.vue";
import CategoryIcon from "@/components/CategoryIcon.vue";
import { useDashboard, useExpenses } from "@/lib/queries";
import { formatEur, formatShortDate, CATEGORY_LABELS } from "@/lib/format";

const { data: dashboard } = useDashboard();
const { data: expenses, isPending, isError } = useExpenses();
</script>

<template>
  <AsyncBlock :loading="isPending" :error="isError">
    <div class="space-y-4">
      <BalanceCard
        v-if="dashboard"
        :label="`Total ${dashboard.monthLabel}`"
        :amount-cents="dashboard.totalCents"
        :previous-cents="dashboard.previousMonthTotalCents"
        :previous-month-label="dashboard.previousMonthLabel"
        :prediction-cents="dashboard.predictionNextMonthCents"
        :prediction-month-label="dashboard.predictionMonthLabel"
        :trend-series="dashboard.spendTrend"
      />

      <AppCard title="Movimientos">
        <ul v-if="expenses && expenses.length" class="grid gap-x-8 sm:grid-cols-2">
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
        <p v-else class="py-6 text-center text-sm text-slate-500 dark:text-slate-400">
          No hay gastos este mes.
        </p>
      </AppCard>
    </div>
  </AsyncBlock>
</template>
