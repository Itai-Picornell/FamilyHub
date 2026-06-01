<script setup lang="ts">
import { CircleCheck, CircleX, Info, X } from "lucide-vue-next";
import { toastState, dismiss, type ToastKind } from "@/lib/toast";

const icons = { success: CircleCheck, error: CircleX, info: Info };
const iconColor: Record<ToastKind, string> = {
  success: "text-success-500",
  error: "text-danger-500",
  info: "text-brand-500",
};
</script>

<template>
  <Teleport to="body">
    <div
      class="pointer-events-none fixed inset-x-0 top-4 z-[60] flex flex-col items-center gap-2 px-4"
    >
      <TransitionGroup
        enter-active-class="transition duration-200 ease-out"
        enter-from-class="-translate-y-3 opacity-0"
        leave-active-class="transition duration-150 ease-in"
        leave-to-class="opacity-0"
      >
        <div
          v-for="t in toastState.items"
          :key="t.id"
          class="pointer-events-auto flex w-full max-w-sm items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-lg dark:border-slate-700 dark:bg-slate-800"
        >
          <component :is="icons[t.kind]" :class="iconColor[t.kind]" class="size-5 shrink-0" />
          <span class="flex-1 text-sm font-medium text-slate-700 dark:text-slate-200">
            {{ t.message }}
          </span>
          <button
            type="button"
            aria-label="Cerrar"
            class="text-slate-400 transition hover:text-slate-600 dark:hover:text-slate-200"
            @click="dismiss(t.id)"
          >
            <X class="size-4" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>
