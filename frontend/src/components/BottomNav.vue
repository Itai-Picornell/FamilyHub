<script setup lang="ts">
import { navItems } from "@/lib/nav";

// Mobile-only bottom navigation. On desktop SideNav takes over.
</script>

<template>
  <nav
    class="fixed inset-x-0 bottom-0 z-20 border-t border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 md:hidden"
  >
    <ul class="flex justify-around">
      <li v-for="item in navItems" :key="item.to" class="flex-1">
        <RouterLink
          :to="item.to"
          class="flex flex-col items-center gap-1 py-2.5 text-xs font-medium text-slate-500 transition-colors hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200"
          active-class="!text-brand-600 dark:!text-brand-400"
        >
          <component :is="item.icon" class="size-5" :stroke-width="2" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
