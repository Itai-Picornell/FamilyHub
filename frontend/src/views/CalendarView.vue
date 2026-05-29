<script setup lang="ts">
import { computed, ref } from "vue";
import { MapPin } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import DateChip from "@/components/DateChip.vue";
import FabButton from "@/components/FabButton.vue";
import { mockEvents } from "@/data/mock";
import { EVENT_TYPE_LABELS } from "@/lib/format";
import type { CalendarEvent } from "@/types";

// TODO: replace with TanStack Query → pwa-api /events (read + create).
const events = ref<CalendarEvent[]>([...mockEvents]);

const sorted = computed(() =>
  [...events.value].sort((a, b) => a.eventDate.localeCompare(b.eventDate)),
);

function addEvent() {
  // TODO: swap this quick prompt for a proper modal form + POST to the API.
  const title = window.prompt("Nuevo evento (título):");
  if (!title?.trim()) return;
  const date = window.prompt("Fecha (AAAA-MM-DD):", new Date().toISOString().slice(0, 10));
  if (!date?.match(/^\d{4}-\d{2}-\d{2}$/)) return;
  events.value.push({
    id: crypto.randomUUID(),
    title: title.trim(),
    eventDate: date,
    eventType: "otros",
  });
}
</script>

<template>
  <div class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
    <AppCard v-for="ev in sorted" :key="ev.id">
      <div class="flex items-center gap-3">
        <DateChip :date="ev.eventDate" />
        <div class="min-w-0 flex-1">
          <p class="font-semibold">{{ ev.title }}</p>
          <p class="mt-0.5 text-sm text-slate-500 dark:text-slate-400">
            <span v-if="ev.eventTime">{{ ev.eventTime }} · </span>{{ EVENT_TYPE_LABELS[ev.eventType] }}
          </p>
        </div>
      </div>
      <p
        v-if="ev.location"
        class="mt-3 flex items-center gap-1.5 border-t border-slate-100 pt-3 text-sm text-slate-500 dark:border-slate-700/60 dark:text-slate-400"
      >
        <MapPin class="size-4 text-slate-400" /> {{ ev.location }}
      </p>
    </AppCard>
  </div>

  <FabButton label="Añadir evento" @click="addEvent" />
</template>
