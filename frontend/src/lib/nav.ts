import { LayoutDashboard, Wallet, Calendar, ShoppingCart, StickyNote } from "lucide-vue-next";
import type { Component } from "vue";

export interface NavItem {
  to: string;
  label: string;
  icon: Component;
}

// Shared by Sidebar (desktop) and BottomNav (mobile).
export const navItems: NavItem[] = [
  { to: "/dashboard", label: "Inicio", icon: LayoutDashboard },
  { to: "/gastos", label: "Gastos", icon: Wallet },
  { to: "/calendario", label: "Agenda", icon: Calendar },
  { to: "/compra", label: "Compra", icon: ShoppingCart },
  { to: "/notas", label: "Notas", icon: StickyNote },
];
