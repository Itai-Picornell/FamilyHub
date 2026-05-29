<script setup lang="ts">
import { computed } from "vue";
import { ArrowUpRight, ArrowDownRight } from "lucide-vue-next";
import Sparkline from "@/components/Sparkline.vue";
import { formatEur } from "@/lib/format";

const props = defineProps<{
  label: string;
  amountCents: number;
  previousCents: number;
  previousMonthLabel: string;
  predictionCents: number;
  predictionMonthLabel: string;
  trendSeries: number[];
}>();

// % change vs previous period. Positive = spent more (bad).
const trendPct = computed(() =>
  props.previousCents > 0
    ? Math.round(((props.amountCents - props.previousCents) / props.previousCents) * 100)
    : 0,
);
const up = computed(() => trendPct.value >= 0);

// Cherry red when spending rose, green when it fell.
const lineColor = computed(() => (up.value ? "#e0584e" : "#32d583"));
</script>

<template>
  <!-- Always-dark "bank card" surface: premium contrast in both themes. -->
  <section
    class="relative overflow-hidden rounded-3xl bg-slate-900 p-6 text-white shadow-xl ring-1 ring-white/5 sm:p-8"
  >
    <!-- background trend line -->
    <Sparkline
      class="pointer-events-none absolute inset-x-0 bottom-0 h-28 w-full"
      :values="trendSeries"
      :color="lineColor"
    />

    <div class="relative">
      <p class="text-sm font-medium text-slate-400">{{ label }}</p>
      <p class="mt-1 text-4xl font-bold tracking-tight tabular-nums sm:text-5xl">
        {{ formatEur(amountCents) }}
      </p>

      <!-- Footer metrics: trend + prediction -->
      <div class="mt-6 grid grid-cols-2 gap-4 border-t border-white/10 pt-4">
        <div>
          <p class="text-xs text-slate-400">vs {{ previousMonthLabel }}</p>
          <p
            class="mt-1 flex items-center gap-1 text-base font-semibold tabular-nums"
            :class="up ? 'text-danger-400' : 'text-success-400'"
          >
            <component :is="up ? ArrowUpRight : ArrowDownRight" class="size-4" :stroke-width="2.5" />
            {{ Math.abs(trendPct) }}%
          </p>
        </div>
        <div class="border-l border-white/10 pl-4">
          <p class="text-xs text-slate-400">Previsión {{ predictionMonthLabel }}</p>
          <p class="mt-1 text-base font-semibold tabular-nums text-white">
            {{ formatEur(predictionCents) }}
          </p>
        </div>
      </div>
    </div>
  </section>
</template>
