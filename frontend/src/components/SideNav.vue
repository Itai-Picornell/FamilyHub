<script setup lang="ts">
import { Home } from "lucide-vue-next";
import { navItems } from "@/lib/nav";

// Desktop-only sidebar. Hidden on mobile (BottomNav takes over there).
</script>

<template>
  <aside
    class="hidden w-60 shrink-0 flex-col border-r border-slate-200 bg-white/40 p-4 dark:border-slate-800 dark:bg-slate-900/40 md:sticky md:top-0 md:flex md:h-screen"
  >
    <!-- Brand -->
    <div class="mb-6 flex items-center gap-2 px-3 py-2">
      <Home class="size-6 text-brand-500" />
      <span class="text-lg font-bold">Family Hub</span>
    </div>

    <!-- Nav -->
    <nav class="flex flex-col gap-1">
      <RouterLink
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
        active-class="!bg-brand-50 !text-brand-700 dark:!bg-brand-500/15 dark:!text-brand-400"
      >
        <component :is="item.icon" class="size-5" :stroke-width="2" />
        {{ item.label }}
      </RouterLink>
    </nav>
  </aside>
</template>
