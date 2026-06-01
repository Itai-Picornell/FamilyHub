<script setup lang="ts">
import { computed, ref } from "vue";
import { Check, ShoppingCart, Trash2 } from "lucide-vue-next";
import AppCard from "@/components/AppCard.vue";
import AsyncBlock from "@/components/AsyncBlock.vue";
import BaseModal from "@/components/BaseModal.vue";
import FabButton from "@/components/FabButton.vue";
import {
  useShopping,
  useAddShopping,
  useSetShoppingStatus,
  useDeleteShopping,
} from "@/lib/queries";
import { confirm } from "@/lib/confirm";
import type { ShoppingItem } from "@/types";

const { data: items, isPending, isError } = useShopping();
const addItem = useAddShopping();
const setStatus = useSetShoppingStatus();
const removeItem = useDeleteShopping();

const all = computed(() => items.value ?? []);
const pending = computed(() => all.value.filter((i) => i.status === "pending"));
const bought = computed(() => all.value.filter((i) => i.status === "bought"));
const progress = computed(() =>
  all.value.length ? Math.round((bought.value.length / all.value.length) * 100) : 0,
);

const showAdd = ref(false);
const form = ref({ item: "", quantity: "" });

function toggle(i: ShoppingItem) {
  setStatus.mutate({ id: i.id, status: i.status === "pending" ? "bought" : "pending" });
}

async function remove(i: ShoppingItem) {
  if (await confirm({ message: `¿Quitar "${i.item}" de la lista?`, confirmLabel: "Quitar", danger: true })) {
    removeItem.mutate(i.id);
  }
}

function submitAdd() {
  if (!form.value.item.trim()) return;
  addItem.mutate({
    item: form.value.item.trim(),
    quantity: form.value.quantity.trim() || undefined,
  });
  form.value = { item: "", quantity: "" };
  showAdd.value = false;
}
</script>

<template>
  <AsyncBlock :loading="isPending" :error="isError">
    <div class="space-y-4">
      <!-- Progress summary -->
      <AppCard>
        <div class="flex items-center gap-4">
          <div
            class="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-slate-100 text-slate-500 dark:bg-slate-700/60 dark:text-slate-300"
          >
            <ShoppingCart class="size-6" :stroke-width="1.75" />
          </div>
          <div class="flex-1">
            <p class="font-semibold">Lista de la compra</p>
            <p class="text-sm text-slate-500 dark:text-slate-400">
              {{ pending.length }} pendientes · {{ bought.length }} comprados
            </p>
          </div>
          <span class="text-2xl font-bold tabular-nums text-brand-600 dark:text-brand-400">
            {{ progress }}%
          </span>
        </div>
        <div class="mt-4 h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
          <div
            class="h-full rounded-full bg-brand-500 transition-all"
            :style="{ width: progress + '%' }"
          />
        </div>
      </AppCard>

      <div class="grid items-start gap-4 md:grid-cols-2">
        <!-- Por comprar -->
        <AppCard :title="`Por comprar · ${pending.length}`">
          <ul class="-mx-2 space-y-0.5">
            <li
              v-for="i in pending"
              :key="i.id"
              class="group flex items-center gap-3 rounded-xl px-2 py-2.5 transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/50"
            >
              <button
                type="button"
                aria-label="Marcar comprado"
                class="size-5 shrink-0 rounded-full border-2 border-slate-300 transition hover:border-brand-500 dark:border-slate-600"
                @click="toggle(i)"
              />
              <span class="flex-1 font-medium">{{ i.item }}</span>
              <span
                v-if="i.quantity"
                class="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-500 dark:bg-slate-700 dark:text-slate-300"
              >
                {{ i.quantity }}
              </span>
              <button
                type="button"
                aria-label="Quitar"
                class="text-slate-400 transition hover:text-danger-500 dark:text-slate-500"
                @click="remove(i)"
              >
                <Trash2 class="size-4" />
              </button>
            </li>
            <li
              v-if="!pending.length"
              class="px-2 py-4 text-center text-sm text-slate-500 dark:text-slate-400"
            >
              Nada pendiente 🎉
            </li>
          </ul>
        </AppCard>

        <!-- Comprado -->
        <AppCard v-if="bought.length" :title="`Comprado · ${bought.length}`">
          <ul class="-mx-2 space-y-0.5">
            <li
              v-for="i in bought"
              :key="i.id"
              class="group flex items-center gap-3 rounded-xl px-2 py-2.5 transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/50"
            >
              <button
                type="button"
                aria-label="Marcar pendiente"
                class="flex size-5 shrink-0 items-center justify-center rounded-full bg-success-500 text-white transition hover:opacity-80"
                @click="toggle(i)"
              >
                <Check class="size-3.5" :stroke-width="3" />
              </button>
              <span class="flex-1 text-slate-400 line-through dark:text-slate-500">{{ i.item }}</span>
              <button
                type="button"
                aria-label="Quitar"
                class="text-slate-400 transition hover:text-danger-500 dark:text-slate-500"
                @click="remove(i)"
              >
                <Trash2 class="size-4" />
              </button>
            </li>
          </ul>
        </AppCard>
      </div>
    </div>
  </AsyncBlock>

  <FabButton label="Añadir artículo" @click="showAdd = true" />

  <BaseModal :open="showAdd" title="Añadir a la compra" @close="showAdd = false">
    <form class="space-y-4" @submit.prevent="submitAdd">
      <div>
        <label class="field-label">Artículo</label>
        <input v-model="form.item" class="input" placeholder="Leche" />
      </div>
      <div>
        <label class="field-label">Cantidad <span class="text-slate-400">(opcional)</span></label>
        <input v-model="form.quantity" class="input" placeholder="2 litros" />
      </div>
      <button
        type="submit"
        :disabled="!form.item.trim() || addItem.isPending.value"
        class="w-full rounded-xl bg-brand-600 py-2.5 font-semibold text-white transition hover:bg-brand-700 disabled:opacity-50"
      >
        Añadir
      </button>
    </form>
  </BaseModal>
</template>
