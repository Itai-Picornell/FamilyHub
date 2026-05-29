import type { Component } from "vue";
import {
  Utensils,
  Hammer,
  Zap,
  Droplets,
  Flame,
  Wifi,
  Car,
  PartyPopper,
  House,
  HeartPulse,
  Tag,
} from "lucide-vue-next";
import type { ExpenseCategory } from "@/types";

// Curated, harmonious categorical palette for charts and legends.
export const CATEGORY_COLORS: Record<ExpenseCategory, string> = {
  obra: "#0d9488", // teal-600 (brand)
  comida: "#3b82f6", // blue-500
  luz: "#f59e0b", // amber-500
  agua: "#06b6d4", // cyan-500
  gas: "#ef4444", // red-500
  telefono_internet: "#8b5cf6", // violet-500
  transporte: "#22c55e", // green-500
  ocio: "#ec4899", // pink-500
  hogar: "#6366f1", // indigo-500
  salud: "#14b8a6", // teal-500
  otros: "#94a3b8", // slate-400
};

// A meaningful icon per category — far more professional than a plain dot.
export const CATEGORY_ICONS: Record<ExpenseCategory, Component> = {
  comida: Utensils,
  obra: Hammer,
  luz: Zap,
  agua: Droplets,
  gas: Flame,
  telefono_internet: Wifi,
  transporte: Car,
  ocio: PartyPopper,
  hogar: House,
  salud: HeartPulse,
  otros: Tag,
};
