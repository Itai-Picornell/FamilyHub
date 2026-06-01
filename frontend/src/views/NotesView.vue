<script setup lang="ts">
import { computed } from "vue";
import { StickyNote, Clock, Trash2 } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import FabButton from "@/components/FabButton.vue";
import { useNotes, useAddNote, useDeleteNote } from "@/lib/queries";
import { formatShortDate } from "@/lib/format";
import type { Note } from "@/types";

const { data: notes, isPending, isError } = useNotes();
const addNote = useAddNote();
const removeNote = useDeleteNote();

const list = computed(() => notes.value ?? []);

function remove(note: Note) {
  if (window.confirm(`¿Borrar la nota "${note.title ?? note.content.slice(0, 30)}"?`)) {
    removeNote.mutate(note.id);
  }
}

function onAdd() {
  const content = window.prompt("Nueva nota:");
  if (!content?.trim()) return;
  addNote.mutate({ content: content.trim() });
}
</script>

<template>
  <AsyncBlock :loading="isPending" :error="isError">
    <div class="grid items-start gap-4 md:grid-cols-2 lg:grid-cols-3">
      <AppCard v-for="note in list" :key="note.id" class="group">
        <div class="mb-2.5 flex items-center gap-2">
          <span
            class="flex size-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-500 dark:bg-slate-700/60 dark:text-slate-300"
          >
            <StickyNote class="size-4" :stroke-width="1.75" />
          </span>
          <h3 class="min-w-0 flex-1 truncate font-semibold">{{ note.title ?? "Nota" }}</h3>
          <button
            type="button"
            aria-label="Borrar nota"
            class="shrink-0 text-slate-300 opacity-0 transition group-hover:opacity-100 hover:text-danger-500 dark:text-slate-600"
            @click="remove(note)"
          >
            <Trash2 class="size-4" />
          </button>
        </div>

        <p class="leading-relaxed text-slate-600 dark:text-slate-300">{{ note.content }}</p>

        <p class="mt-3 flex items-center gap-1.5 text-xs text-slate-400 dark:text-slate-500">
          <Clock class="size-3.5" /> {{ formatShortDate(note.createdAt) }}
        </p>
      </AppCard>

      <p
        v-if="!list.length"
        class="col-span-full py-6 text-center text-sm text-slate-500 dark:text-slate-400"
      >
        No hay notas todavía.
      </p>
    </div>
  </AsyncBlock>

  <FabButton label="Añadir nota" :disabled="addNote.isPending.value" @click="onAdd" />
</template>
