// TanStack Query hooks over the pwa-api. Reads are cached (staleTime set
// globally in main.ts); writes invalidate the affected lists so the UI
// refreshes automatically.

import { useMutation, useQuery, useQueryClient } from "@tanstack/vue-query";
import { apiGet, apiPost } from "@/lib/api";
import { toast } from "@/lib/toast";
import type { CalendarEvent, DashboardData, Expense, Note, ShoppingItem } from "@/types";

// --- Reads -------------------------------------------------------------------

export const useDashboard = () =>
  useQuery({ queryKey: ["dashboard"], queryFn: () => apiGet<DashboardData>("/dashboard") });

export const useExpenses = () =>
  useQuery({ queryKey: ["expenses"], queryFn: () => apiGet<Expense[]>("/expenses") });

export const useEvents = () =>
  useQuery({ queryKey: ["events"], queryFn: () => apiGet<CalendarEvent[]>("/events") });

export const useShopping = () =>
  useQuery({ queryKey: ["shopping"], queryFn: () => apiGet<ShoppingItem[]>("/shopping") });

export const useNotes = () =>
  useQuery({ queryKey: ["notes"], queryFn: () => apiGet<Note[]>("/notes") });

// --- Writes (quick-add) ------------------------------------------------------

export function useAddShopping() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { item: string; quantity?: string }) =>
      apiPost<ShoppingItem>("/shopping", body),
    onSuccess: () => {
      toast.success("Añadido a la compra");
      void qc.invalidateQueries({ queryKey: ["shopping"] });
    },
  });
}

export function useAddNote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { content: string; title?: string }) => apiPost<Note>("/notes", body),
    onSuccess: () => {
      toast.success("Nota guardada");
      void qc.invalidateQueries({ queryKey: ["notes"] });
    },
  });
}

export function useAddEvent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      title: string;
      eventDate: string;
      eventType?: string;
      eventTime?: string;
      location?: string;
    }) => apiPost<CalendarEvent>("/events", body),
    onSuccess: () => {
      toast.success("Evento añadido");
      void qc.invalidateQueries({ queryKey: ["events"] });
      void qc.invalidateQueries({ queryKey: ["dashboard"] }); // dashboard shows upcoming events
    },
  });
}

// --- Mutations (update / delete) ---------------------------------------------

export function useSetShoppingStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (p: { id: string; status: "pending" | "bought" }) =>
      apiPost(`/shopping/${p.id}/status`, { status: p.status }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["shopping"] }),
  });
}

export function useDeleteShopping() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiPost(`/shopping/${id}/delete`),
    onSuccess: () => {
      toast.success("Quitado de la lista");
      void qc.invalidateQueries({ queryKey: ["shopping"] });
    },
  });
}

export function useDeleteNote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiPost(`/notes/${id}/delete`),
    onSuccess: () => {
      toast.success("Nota borrada");
      void qc.invalidateQueries({ queryKey: ["notes"] });
    },
  });
}

export function useDeleteEvent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (e: { id: string; eventDate: string }) =>
      apiPost(`/events/${e.id}/delete?date=${e.eventDate}`),
    onSuccess: () => {
      toast.success("Evento borrado");
      void qc.invalidateQueries({ queryKey: ["events"] });
      void qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useDeleteExpense() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (e: { id: string; expenseDate: string }) =>
      apiPost(`/expenses/${e.id}/delete?date=${e.expenseDate}`),
    onSuccess: () => {
      toast.success("Gasto borrado");
      void qc.invalidateQueries({ queryKey: ["expenses"] });
      void qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
