import { defineStore } from "pinia";

type Theme = "light" | "dark";

const STORAGE_KEY = "family-hub-theme";

function systemPrefersDark(): boolean {
  return window.matchMedia("(prefers-color-scheme: dark)").matches;
}

function initialTheme(): Theme {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === "light" || saved === "dark") return saved;
  return systemPrefersDark() ? "dark" : "light";
}

/** UI-only state (no server data) — exactly what Pinia is for. */
export const useThemeStore = defineStore("theme", {
  state: () => ({
    theme: initialTheme() as Theme,
  }),
  actions: {
    apply() {
      document.documentElement.classList.toggle("dark", this.theme === "dark");
    },
    toggle() {
      this.theme = this.theme === "dark" ? "light" : "dark";
      localStorage.setItem(STORAGE_KEY, this.theme);
      this.apply();
    },
  },
});
