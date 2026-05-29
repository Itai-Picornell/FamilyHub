import type { ExpenseCategory, EventType } from "@/types";

/** Cents (int) → "12,50 €" in Spanish locale. */
export function formatEur(cents: number): string {
  return new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
  }).format(cents / 100);
}

/** ISO date → "3 jun" style short label. */
export function formatShortDate(iso: string): string {
  return new Intl.DateTimeFormat("es-ES", {
    day: "numeric",
    month: "short",
  }).format(new Date(iso));
}

export const CATEGORY_LABELS: Record<ExpenseCategory, string> = {
  comida: "Comida",
  obra: "Obra",
  luz: "Luz",
  agua: "Agua",
  gas: "Gas",
  telefono_internet: "Teléfono e Internet",
  transporte: "Transporte",
  ocio: "Ocio",
  hogar: "Hogar",
  salud: "Salud",
  otros: "Otros",
};

export const EVENT_TYPE_LABELS: Record<EventType, string> = {
  obra: "Obra",
  cita: "Cita",
  cumpleanos: "Cumpleaños",
  recordatorio: "Recordatorio",
  personal: "Personal",
  otros: "Otros",
};
