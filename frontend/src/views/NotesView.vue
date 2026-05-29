<script setup lang="ts">
import { ref } from "vue";
import { StickyNote, Clock } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import FabButton from "@/components/FabButton.vue";
import { mockNotes } from "@/data/mock";
import { formatShortDate } from "@/lib/format";
import type { Note } from "@/types";

// TODO: replace with TanStack Query → pwa-api /notes (read + create).
const notes = ref<Note[]>([...mockNotes]);

function addNote() {
  // TODO: swap this quick prompt for a proper modal form + POST to the API.
  const content = window.prompt("Nueva nota:");
  if (!content?.trim()) return;
  notes.value.unshift({
    id: crypto.randomUUID(),
    content: content.trim(),
    createdAt: new Date().toISOString().slice(0, 10),
  });
}
</script>

<template>
  <div class="grid items-start gap-4 md:grid-cols-2 lg:grid-cols-3">
    <AppCard v-for="note in notes" :key="note.id">
      <div class="mb-2.5 flex items-center gap-2">
        <span
          class="flex size-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-500 dark:bg-slate-700/60 dark:text-slate-300"
        >
          <StickyNote class="size-4" :stroke-width="1.75" />
        </span>
        <h3 class="truncate font-semibold">{{ note.title ?? "Nota" }}</h3>
      </div>

      <p class="leading-relaxed text-slate-600 dark:text-slate-300">{{ note.content }}</p>

      <p class="mt-3 flex items-center gap-1.5 text-xs text-slate-400 dark:text-slate-500">
        <Clock class="size-3.5" /> {{ formatShortDate(note.createdAt) }}
      </p>
    </AppCard>

    <p v-if="!notes.length" class="text-sm text-slate-500 dark:text-slate-400">
      No hay notas todavía.
    </p>
  </div>

  <FabButton label="Añadir nota" @click="addNote" />
</template>
