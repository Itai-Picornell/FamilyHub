// Promise-based confirm dialog. `confirm(...)` opens ConfirmDialog (mounted once
// in App.vue) and resolves true/false. Usage:
//   if (await confirm({ message: "¿Borrar?" })) remove();

import { reactive } from "vue";

interface ConfirmOptions {
  title?: string;
  message: string;
  confirmLabel?: string;
  danger?: boolean;
}

export const confirmState = reactive({
  open: false,
  title: "",
  message: "",
  confirmLabel: "Aceptar",
  danger: false,
  _resolve: null as ((v: boolean) => void) | null,
});

export function confirm(options: ConfirmOptions): Promise<boolean> {
  confirmState.title = options.title ?? "¿Estás seguro?";
  confirmState.message = options.message;
  confirmState.confirmLabel = options.confirmLabel ?? "Aceptar";
  confirmState.danger = options.danger ?? false;
  confirmState.open = true;
  return new Promise((resolve) => {
    confirmState._resolve = resolve;
  });
}

export function answer(value: boolean): void {
  confirmState.open = false;
  confirmState._resolve?.(value);
  confirmState._resolve = null;
}
