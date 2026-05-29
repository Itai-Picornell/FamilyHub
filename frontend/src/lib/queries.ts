// TanStack Query hooks over the pwa-api. Reads are cached (staleTime set
// globally in main.ts); writes invalidate the affected lists so the UI
// refreshes automatically.

import { useMutation, useQuery, useQueryClient } from "@tanstack/vue-query";
import { apiGet, apiPost } from "@/lib/api";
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
    onSuccess: () => qc.invalidateQueries({ queryKey: ["shopping"] }),
  });
}

export function useAddNote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { content: string; title?: string }) => apiPost<Note>("/notes", body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notes"] }),
  });
}

export function useAddEvent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { title: string; eventDate: string; eventType?: string }) =>
      apiPost<CalendarEvent>("/events", body),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["events"] });
      void qc.invalidateQueries({ queryKey: ["dashboard"] }); // dashboard shows upcoming events
    },
  });
}
