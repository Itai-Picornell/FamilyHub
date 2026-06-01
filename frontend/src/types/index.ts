// Shared domain types for the PWA. Money is in cents (int), like the backend.

export type ExpenseCategory =
  | "comida"
  | "obra"
  | "luz"
  | "agua"
  | "gas"
  | "telefono_internet"
  | "transporte"
  | "ocio"
  | "hogar"
  | "salud"
  | "otros";

export interface Expense {
  id: string;
  amountCents: number;
  category: ExpenseCategory;
  vendor: string;
  expenseDate: string; // ISO YYYY-MM-DD
  description?: string;
}

export type EventType =
  | "obra"
  | "cita"
  | "cumpleanos"
  | "recordatorio"
  | "personal"
  | "otros";

export interface CalendarEvent {
  id: string;
  title: string;
  eventDate: string; // ISO YYYY-MM-DD
  eventTime?: string; // HH:MM
  eventType: EventType;
  location?: string;
}

export interface ShoppingItem {
  id: string;
  item: string;
  quantity?: string;
  status: "pending" | "bought";
}

export interface Note {
  id: string;
  title?: string;
  content: string;
  createdAt: string;
}

export interface DashboardData {
  monthLabel: string;
  previousMonthLabel: string; // e.g. "abril"
  predictionMonthLabel: string; // e.g. "junio"
  totalCents: number;
  previousMonthTotalCents: number;
  byCategoryCents: Record<string, number>;
  predictionNextMonthCents: number;
  predictionByCategoryCents: Record<string, number>;
  avgDailyCents: number;
  topExpenseCents: number;
  movementCount: number;
  spendTrend: number[]; // last few months' totals, for the balance sparkline
  upcomingEvents: CalendarEvent[];
}
