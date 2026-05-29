<script setup lang="ts">
import { Plus } from "lucide-vue-next";

// Floating action button, bottom-right. Sits above the mobile bottom nav
// (bottom-24) and closer to the edge on desktop (md:bottom-8).
defineProps<{ label: string; disabled?: boolean }>();
defineEmits<{ (e: "click"): void }>();
</script>

<template>
  <button
    type="button"
    :aria-label="label"
    :title="label"
    :disabled="disabled"
    class="fixed bottom-24 right-5 z-30 flex size-12 items-center justify-center rounded-full bg-brand-600 text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-700 active:scale-95 disabled:opacity-50 md:bottom-8"
    @click="$emit('click')"
  >
    <Plus class="size-6" :stroke-width="2.5" />
  </button>
</template>
