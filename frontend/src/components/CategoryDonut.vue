<script setup lang="ts">
import { computed } from "vue";

interface Segment {
  label: string;
  value: number;
  color: string;
}

const props = withDefaults(
  defineProps<{
    segments: Segment[];
    size?: number;
    thickness?: number;
    centerLabel?: string;
    centerSub?: string;
  }>(),
  { size: 168, thickness: 22 },
);

const radius = computed(() => (props.size - props.thickness) / 2);
const circumference = computed(() => 2 * Math.PI * radius.value);
const total = computed(() => props.segments.reduce((s, x) => s + x.value, 0) || 1);

// Each arc: dash length proportional to its value, offset by the cumulative
// length of previous arcs. The whole ring is rotated -90° to start at 12 o'clock.
const arcs = computed(() => {
  let acc = 0;
  return props.segments.map((s) => {
    const dash = (s.value / total.value) * circumference.value;
    const arc = {
      color: s.color,
      dasharray: `${dash} ${circumference.value - dash}`,
      dashoffset: -acc,
    };
    acc += dash;
    return arc;
  });
});
</script>

<template>
  <div class="relative shrink-0" :style="{ width: size + 'px', height: size + 'px' }">
    <svg
      :width="size"
      :height="size"
      :viewBox="`0 0 ${size} ${size}`"
      class="-rotate-90"
    >
      <!-- track -->
      <circle
        :cx="size / 2"
        :cy="size / 2"
        :r="radius"
        fill="none"
        :stroke-width="thickness"
        class="stroke-slate-200 dark:stroke-slate-700"
      />
      <!-- segments -->
      <circle
        v-for="(a, i) in arcs"
        :key="i"
        :cx="size / 2"
        :cy="size / 2"
        :r="radius"
        fill="none"
        :stroke="a.color"
        :stroke-width="thickness"
        :stroke-dasharray="a.dasharray"
        :stroke-dashoffset="a.dashoffset"
        stroke-linecap="butt"
      />
    </svg>

    <!-- center label -->
    <div
      v-if="centerLabel"
      class="absolute inset-0 flex flex-col items-center justify-center text-center"
    >
      <span class="text-xl font-bold tabular-nums">{{ centerLabel }}</span>
      <span v-if="centerSub" class="text-xs text-slate-500 dark:text-slate-400">{{ centerSub }}</span>
    </div>
  </div>
</template>
