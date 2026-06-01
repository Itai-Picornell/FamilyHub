<script setup lang="ts">
import { Trash2 } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import BalanceCard from "@/components/BalanceCard.vue";
import CategoryIcon from "@/components/CategoryIcon.vue";
import { useDashboard, useExpenses, useDeleteExpense } from "@/lib/queries";
import { confirm } from "@/lib/confirm";
import { formatEur, formatShortDate, CATEGORY_LABELS } from "@/lib/format";
import type { Expense } from "@/types";

const { data: dashboard } = useDashboard();
const { data: expenses, isPending, isError } = useExpenses();
const removeExpense = useDeleteExpense();

async function remove(e: Expense) {
  const ok = await confirm({
    message: `¿Borrar el gasto de ${e.vendor} (${formatEur(e.amountCents)})?`,
    confirmLabel: "Borrar",
    danger: true,
  });
  if (ok) removeExpense.mutate({ id: e.id, expenseDate: e.expenseDate });
}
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
            class="group flex items-center gap-3 border-b border-slate-100 py-3 last:border-0 dark:border-slate-800"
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
            <button
              type="button"
              aria-label="Borrar gasto"
              class="shrink-0 text-slate-400 transition hover:text-danger-500 dark:text-slate-500"
              @click="remove(e)"
            >
              <Trash2 class="size-4" />
            </button>
          </li>
        </ul>
        <p v-else class="py-6 text-center text-sm text-slate-500 dark:text-slate-400">
          No hay gastos este mes.
        </p>
      </AppCard>
    </div>
  </AsyncBlock>
</template>
