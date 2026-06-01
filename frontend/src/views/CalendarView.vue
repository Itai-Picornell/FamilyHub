<script setup lang="ts">
import { computed } from "vue";
import { MapPin, Trash2 } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import DateChip from "@/components/DateChip.vue";
import FabButton from "@/components/FabButton.vue";
import { useEvents, useAddEvent, useDeleteEvent } from "@/lib/queries";
import { EVENT_TYPE_LABELS } from "@/lib/format";
import type { CalendarEvent } from "@/types";

const { data: events, isPending, isError } = useEvents();
const addEvent = useAddEvent();
const removeEvent = useDeleteEvent();

// The API already returns upcoming events sorted; sort again defensively.
const sorted = computed(() =>
  [...(events.value ?? [])].sort((a, b) => a.eventDate.localeCompare(b.eventDate)),
);

function remove(ev: CalendarEvent) {
  if (window.confirm(`¿Borrar el evento "${ev.title}"?`)) {
    removeEvent.mutate({ id: ev.id, eventDate: ev.eventDate });
  }
}

function onAdd() {
  // TODO: swap this quick prompt for a proper modal form.
  const title = window.prompt("Nuevo evento (título):");
  if (!title?.trim()) return;
  const date = window.prompt("Fecha (AAAA-MM-DD):", new Date().toISOString().slice(0, 10));
  if (!date?.match(/^\d{4}-\d{2}-\d{2}$/)) return;
  addEvent.mutate({ title: title.trim(), eventDate: date, eventType: "otros" });
}
</script>

<template>
  <AsyncBlock :loading="isPending" :error="isError">
    <div class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      <AppCard v-for="ev in sorted" :key="ev.id" class="group">
        <div class="flex items-center gap-3">
          <DateChip :date="ev.eventDate" />
          <div class="min-w-0 flex-1">
            <p class="font-semibold">{{ ev.title }}</p>
            <p class="mt-0.5 text-sm text-slate-500 dark:text-slate-400">
              <span v-if="ev.eventTime">{{ ev.eventTime }} · </span
              >{{ EVENT_TYPE_LABELS[ev.eventType] }}
            </p>
          </div>
          <button
            type="button"
            aria-label="Borrar evento"
            class="shrink-0 self-start text-slate-300 opacity-0 transition group-hover:opacity-100 hover:text-danger-500 dark:text-slate-600"
            @click="remove(ev)"
          >
            <Trash2 class="size-4" />
          </button>
        </div>
        <p
          v-if="ev.location"
          class="mt-3 flex items-center gap-1.5 border-t border-slate-100 pt-3 text-sm text-slate-500 dark:border-slate-700/60 dark:text-slate-400"
        >
          <MapPin class="size-4 text-slate-400" /> {{ ev.location }}
        </p>
      </AppCard>

      <p
        v-if="!sorted.length"
        class="col-span-full py-6 text-center text-sm text-slate-500 dark:text-slate-400"
      >
        No hay eventos próximos.
      </p>
    </div>
  </AsyncBlock>

  <FabButton label="Añadir evento" :disabled="addEvent.isPending.value" @click="onAdd" />
</template>
