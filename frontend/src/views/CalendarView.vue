<script setup lang="ts">
import { computed, ref } from "vue";
import { MapPin, Trash2 } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import BaseModal from "@/components/BaseModal.vue";
import DateChip from "@/components/DateChip.vue";
import FabButton from "@/components/FabButton.vue";
import { useEvents, useAddEvent, useDeleteEvent } from "@/lib/queries";
import { confirm } from "@/lib/confirm";
import { EVENT_TYPE_LABELS } from "@/lib/format";
import type { CalendarEvent, EventType } from "@/types";

const { data: events, isPending, isError } = useEvents();
const addEvent = useAddEvent();
const removeEvent = useDeleteEvent();

const sorted = computed(() =>
  [...(events.value ?? [])].sort((a, b) => a.eventDate.localeCompare(b.eventDate)),
);

const eventTypes = Object.entries(EVENT_TYPE_LABELS) as [EventType, string][];

const showAdd = ref(false);
const today = new Date().toISOString().slice(0, 10);
const form = ref({ title: "", eventDate: today, eventType: "otros", eventTime: "", location: "" });

async function remove(ev: CalendarEvent) {
  if (await confirm({ message: `¿Borrar el evento "${ev.title}"?`, confirmLabel: "Borrar", danger: true })) {
    removeEvent.mutate({ id: ev.id, eventDate: ev.eventDate });
  }
}

function submitAdd() {
  if (!form.value.title.trim() || !form.value.eventDate) return;
  addEvent.mutate({
    title: form.value.title.trim(),
    eventDate: form.value.eventDate,
    eventType: form.value.eventType,
    eventTime: form.value.eventTime || undefined,
    location: form.value.location.trim() || undefined,
  });
  form.value = { title: "", eventDate: today, eventType: "otros", eventTime: "", location: "" };
  showAdd.value = false;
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
            class="shrink-0 self-start text-slate-400 transition hover:text-danger-500 dark:text-slate-500"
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

  <FabButton label="Añadir evento" @click="showAdd = true" />

  <BaseModal :open="showAdd" title="Nuevo evento" @close="showAdd = false">
    <form class="space-y-4" @submit.prevent="submitAdd">
      <div>
        <label class="field-label">Título</label>
        <input v-model="form.title" class="input" placeholder="Viene Pedro a la pared" />
      </div>
      <div class="grid grid-cols-2 gap-3">
        <div>
          <label class="field-label">Fecha</label>
          <input v-model="form.eventDate" type="date" class="input" />
        </div>
        <div>
          <label class="field-label">Hora <span class="text-slate-400">(opc.)</span></label>
          <input v-model="form.eventTime" type="time" class="input" />
        </div>
      </div>
      <div>
        <label class="field-label">Tipo</label>
        <select v-model="form.eventType" class="input">
          <option v-for="[value, label] in eventTypes" :key="value" :value="value">{{ label }}</option>
        </select>
      </div>
      <div>
        <label class="field-label">Lugar <span class="text-slate-400">(opcional)</span></label>
        <input v-model="form.location" class="input" placeholder="Casa nueva" />
      </div>
      <button
        type="submit"
        :disabled="!form.title.trim() || addEvent.isPending.value"
        class="w-full rounded-xl bg-brand-600 py-2.5 font-semibold text-white transition hover:bg-brand-700 disabled:opacity-50"
      >
        Añadir evento
      </button>
    </form>
  </BaseModal>
</template>
