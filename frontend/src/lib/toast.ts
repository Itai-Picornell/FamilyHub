// Tiny toast system: a module-level reactive list rendered by ToastHost.vue.
// Usage: toast.success("Añadido"), toast.error("Algo falló").

import { reactive } from "vue";

export type ToastKind = "success" | "error" | "info";

export interface Toast {
  id: number;
  kind: ToastKind;
  message: string;
}

export const toastState = reactive<{ items: Toast[] }>({ items: [] });

let seq = 0;

export function dismiss(id: number): void {
  const i = toastState.items.findIndex((t) => t.id === id);
  if (i !== -1) toastState.items.splice(i, 1);
}

function push(kind: ToastKind, message: string, ms: number): void {
  const id = ++seq;
  toastState.items.push({ id, kind, message });
  window.setTimeout(() => dismiss(id), ms);
}

export const toast = {
  success: (message: string) => push("success", message, 3000),
  error: (message: string) => push("error", message, 5000),
  info: (message: string) => push("info", message, 3000),
};
