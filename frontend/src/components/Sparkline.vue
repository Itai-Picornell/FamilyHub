<script setup lang="ts">
import { computed } from "vue";

// Background trend line. Stretches to its container (preserveAspectRatio none)
// and keeps a constant stroke width (vector-effect non-scaling-stroke).
const props = defineProps<{ values: number[]; color: string }>();

const W = 100;
const H = 100;
const PAD = 16; // vertical breathing room

let _uid = 0;
const gradientId = `spark-grad-${_uid++}`;

const coords = computed(() => {
  const v = props.values;
  if (v.length < 2) return [] as Array<readonly [number, number]>;
  const min = Math.min(...v);
  const max = Math.max(...v);
  const range = max - min || 1;
  return v.map((val, i) => {
    const x = (i / (v.length - 1)) * W;
    const y = H - PAD - ((val - min) / range) * (H - 2 * PAD);
    return [x, y] as const;
  });
});

const line = computed(() => coords.value.map(([x, y]) => `${x},${y}`).join(" "));

const area = computed(() => {
  const c = coords.value;
  if (!c.length) return "";
  return `M0,${H} L${c.map(([x, y]) => `${x},${y}`).join(" L")} L${W},${H} Z`;
});
</script>

<template>
  <svg viewBox="0 0 100 100" preserveAspectRatio="none" fill="none" aria-hidden="true">
    <defs>
      <linearGradient :id="gradientId" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" :stop-color="color" stop-opacity="0.30" />
        <stop offset="100%" :stop-color="color" stop-opacity="0" />
      </linearGradient>
    </defs>
    <path :d="area" :fill="`url(#${gradientId})`" />
    <polyline
      :points="line"
      :stroke="color"
      stroke-width="2.5"
      fill="none"
      stroke-linecap="round"
      stroke-linejoin="round"
      vector-effect="non-scaling-stroke"
    />
  </svg>
</template>
