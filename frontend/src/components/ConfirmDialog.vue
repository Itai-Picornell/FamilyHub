<script setup lang="ts">
import BaseModal from "@/components/BaseModal.vue";
import { confirmState, answer } from "@/lib/confirm";
</script>

<template>
  <BaseModal :open="confirmState.open" :title="confirmState.title" @close="answer(false)">
    <p class="text-slate-600 dark:text-slate-300">{{ confirmState.message }}</p>
    <div class="mt-6 flex justify-end gap-2">
      <button
        type="button"
        class="rounded-xl px-4 py-2.5 font-medium text-slate-600 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-700"
        @click="answer(false)"
      >
        Cancelar
      </button>
      <button
        type="button"
        class="rounded-xl px-4 py-2.5 font-semibold text-white transition"
        :class="
          confirmState.danger ? 'bg-danger-500 hover:bg-danger-600' : 'bg-brand-600 hover:bg-brand-700'
        "
        @click="answer(true)"
      >
        {{ confirmState.confirmLabel }}
      </button>
    </div>
  </BaseModal>
</template>
