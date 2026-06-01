<script setup lang="ts">
import { computed, ref } from "vue";
import { StickyNote, Clock, Trash2 } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import BaseModal from "@/components/BaseModal.vue";
import FabButton from "@/components/FabButton.vue";
import { useNotes, useAddNote, useDeleteNote } from "@/lib/queries";
import { confirm } from "@/lib/confirm";
import { formatShortDate } from "@/lib/format";
import type { Note } from "@/types";

const { data: notes, isPending, isError } = useNotes();
const addNote = useAddNote();
const removeNote = useDeleteNote();

const list = computed(() => notes.value ?? []);

const showAdd = ref(false);
const form = ref({ title: "", content: "" });

async function remove(note: Note) {
  const label = note.title ?? note.content.slice(0, 30);
  if (await confirm({ message: `¿Borrar la nota "${label}"?`, confirmLabel: "Borrar", danger: true })) {
    removeNote.mutate(note.id);
  }
}

function submitAdd() {
  if (!form.value.content.trim()) return;
  addNote.mutate({
    content: form.value.content.trim(),
    title: form.value.title.trim() || undefined,
  });
  form.value = { title: "", content: "" };
  showAdd.value = false;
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
            class="shrink-0 text-slate-400 transition hover:text-danger-500 dark:text-slate-500"
            @click="remove(note)"
          >
            <Trash2 class="size-4" />
          </button>
        </div>

        <p class="leading-relaxed whitespace-pre-line text-slate-600 dark:text-slate-300">
          {{ note.content }}
        </p>

        <p class="mt-3 flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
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

  <FabButton label="Añadir nota" @click="showAdd = true" />

  <BaseModal :open="showAdd" title="Nueva nota" @close="showAdd = false">
    <form class="space-y-4" @submit.prevent="submitAdd">
      <div>
        <label class="field-label">Título <span class="text-slate-400">(opcional)</span></label>
        <input v-model="form.title" class="input" placeholder="WiFi nuevo" />
      </div>
      <div>
        <label class="field-label">Contenido</label>
        <textarea v-model="form.content" rows="4" class="input resize-none" placeholder="Escribe la nota…" />
      </div>
      <button
        type="submit"
        :disabled="!form.content.trim() || addNote.isPending.value"
        class="w-full rounded-xl bg-brand-600 py-2.5 font-semibold text-white transition hover:bg-brand-700 disabled:opacity-50"
      >
        Guardar
      </button>
    </form>
  </BaseModal>
</template>
