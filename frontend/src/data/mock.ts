// Mock data so we can build and iterate the UI before pwa-api exists.
// Swap these for TanStack Query calls to the real API later.

import type {
  CalendarEvent,
  DashboardData,
  Expense,
  Note,
  ShoppingItem,
} from "@/types";

export const mockExpenses: Expense[] = [
  { id: "1", amountCents: 650, category: "comida", vendor: "Mercadona", expenseDate: "2026-05-27", description: "pan y leche" },
  { id: "2", amountCents: 3200, category: "comida", vendor: "Carrefour", expenseDate: "2026-05-20", description: "compra semanal" },
  { id: "3", amountCents: 12000, category: "obra", vendor: "Pedro albañil", expenseDate: "2026-05-22", description: "zócalo cocina" },
  { id: "4", amountCents: 1850, category: "ocio", vendor: "Cine Filmoteca", expenseDate: "2026-05-27" },
  { id: "5", amountCents: 4500, category: "luz", vendor: "Iberdrola", expenseDate: "2026-05-10", description: "factura mayo" },
  { id: "6", amountCents: 2890, category: "transporte", vendor: "Repsol", expenseDate: "2026-05-18", description: "gasolina" },
];

export const mockEvents: CalendarEvent[] = [
  { id: "1", title: "Viene Pedro a la pared", eventDate: "2026-06-03", eventTime: "10:00", eventType: "obra", location: "Casa nueva" },
  { id: "2", title: "Cumpleaños de mamá", eventDate: "2026-06-15", eventType: "cumpleanos" },
  { id: "3", title: "Revisión dentista", eventDate: "2026-06-05", eventTime: "17:30", eventType: "cita" },
  { id: "4", title: "Pagar cuota del seguro", eventDate: "2026-06-01", eventType: "recordatorio" },
];

export const mockShopping: ShoppingItem[] = [
  { id: "1", item: "Leche", quantity: "2 litros", status: "pending" },
  { id: "2", item: "Pan", status: "pending" },
  { id: "3", item: "Huevos", quantity: "docena", status: "pending" },
  { id: "4", item: "Tomates", quantity: "1 kg", status: "pending" },
  { id: "5", item: "Detergente", status: "pending" },
  { id: "6", item: "Papel de cocina", quantity: "4 rollos", status: "pending" },
  { id: "7", item: "Café", status: "bought" },
  { id: "8", item: "Aceite de oliva", quantity: "1 L", status: "bought" },
  { id: "9", item: "Yogures", quantity: "pack 8", status: "bought" },
];

export const mockNotes: Note[] = [
  { id: "1", title: "WiFi nuevo", content: "La red es FibraCasa2026, contraseña en el router del salón.", createdAt: "2026-05-25" },
  { id: "2", title: "Fontanero", content: "Llamar a Juan (600 123 456) para presupuesto del baño antes del 10 de junio.", createdAt: "2026-05-26" },
  { id: "3", title: "Medidas cocina", content: "Encimera: 240 × 60 cm. Hueco lavavajillas: 60 cm. Altura muebles altos: 70 cm.", createdAt: "2026-05-22" },
  { id: "4", title: "Lista pelis", content: "Pendientes de ver el finde: Dune 2, Oppenheimer, la nueva de Almodóvar.", createdAt: "2026-05-20" },
  { id: "5", title: "Regalo aniversario", content: "Mirar la escapada rural que vimos en Toledo. Reservar con tiempo.", createdAt: "2026-05-18" },
];

const totalCents = mockExpenses.reduce((sum, e) => sum + e.amountCents, 0);

export const mockDashboard: DashboardData = {
  monthLabel: "Mayo 2026",
  previousMonthLabel: "abril",
  predictionMonthLabel: "junio",
  totalCents,
  previousMonthTotalCents: 22300, // for the trend vs last month
  byCategoryCents: mockExpenses.reduce<Record<string, number>>((acc, e) => {
    acc[e.category] = (acc[e.category] ?? 0) + e.amountCents;
    return acc;
  }, {}),
  predictionNextMonthCents: 28500,
  avgDailyCents: Math.round(totalCents / 27), // días transcurridos del mes
  topExpenseCents: Math.max(...mockExpenses.map((e) => e.amountCents)),
  movementCount: mockExpenses.length,
  // Últimos 6 meses (céntimos) — alimenta la línea de tendencia del balance.
  spendTrend: [21000, 19500, 22000, 20300, 22300, totalCents],
  upcomingEvents: mockEvents.slice(0, 3),
};
