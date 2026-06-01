<script setup lang="ts">
import { watch, onUnmounted } from "vue";
import { X } from "lucide-vue-next";

const props = defineProps<{ open: boolean; title: string }>();
const emit = defineEmits<{ (e: "close"): void }>();

function onKey(e: KeyboardEvent) {
  if (e.key === "Escape") emit("close");
}

watch(
  () => props.open,
  (open) => {
    if (open) window.addEventListener("keydown", onKey);
    else window.removeEventListener("keydown", onKey);
  },
);

onUnmounted(() => window.removeEventListener("keydown", onKey));
</script>

<template>
  <Teleport to="body">
    <Transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0"
      leave-active-class="transition duration-150 ease-in"
      leave-to-class="opacity-0"
    >
      <div
        v-if="open"
        class="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/40 backdrop-blur-sm sm:items-center sm:p-4"
        @click.self="emit('close')"
      >
        <Transition
          enter-active-class="transition duration-200 ease-out"
          enter-from-class="translate-y-4 opacity-0 sm:translate-y-0 sm:scale-95"
          leave-active-class="transition duration-150 ease-in"
          leave-to-class="opacity-0 sm:scale-95"
          appear
        >
          <div
            v-if="open"
            class="w-full max-w-md rounded-t-3xl bg-white p-5 shadow-xl dark:bg-slate-800 sm:rounded-2xl"
          >
            <div class="mb-4 flex items-center justify-between">
              <h2 class="text-lg font-bold">{{ title }}</h2>
              <button
                type="button"
                aria-label="Cerrar"
                class="rounded-full p-1.5 text-slate-400 transition hover:bg-slate-100 dark:hover:bg-slate-700"
                @click="emit('close')"
              >
                <X class="size-5" />
              </button>
            </div>
            <slot />
          </div>
        </Transition>
      </div>
    </Transition>
  </Teleport>
</template>
