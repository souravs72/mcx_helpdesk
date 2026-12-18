<template>
  <FrappeUIProvider>
    <router-view />
  </FrappeUIProvider>
  <Dialogs />
</template>

<script setup lang="ts">
import { Dialogs } from "@/components/dialogs";
import { useConfigStore } from "@/stores/config";
import { useFavicon } from "@vueuse/core";
import { FrappeUIProvider, setConfig, toast, useColorScheme } from "frappe-ui";
import { storeToRefs } from "pinia";
import { h, onMounted, watch } from "vue";
import { useRoute } from "vue-router";
import Wifi from "~icons/lucide/wifi";
import WifiOff from "~icons/lucide/wifi-off";
import { __ } from "@/translation";

const configStore = useConfigStore();
const { favicon } = storeToRefs(configStore);

useFavicon(favicon);

const route = useRoute();
if (window.apps?.includes("mcx_helpdesk")) {
  const root = document.documentElement;
  root.classList.add("mcx-helpdesk");
  watch(() => route.name, (name) => {
    root.classList.toggle("mcx-tickets", name === "TicketsAgent" || name === "TicketAgent");
    root.classList.toggle("mcx-ticket-list", name === "TicketsAgent");
  }, { immediate: true });
}

if (!localStorage.getItem("theme")) {
  localStorage.setItem("theme", "light");
}
useColorScheme();

onMounted(() => {
  window.addEventListener("online", () => {
    toast(__("You are now online."), {
      icon: () => h(Wifi, { class: "text-ink-base" }),
    });
  });

  window.addEventListener("offline", () => {
    toast(__("You are now offline."), {
      icon: () => h(WifiOff, { class: "text-ink-base" }),
    });
  });
  setConfig("localTimezone", window.timezone?.user);
  setConfig("systemTimezone", window.timezone?.system || null);
});
</script>

<style>
html.mcx-helpdesk {
  --mcx-sidebar: #eaece2;
  --mcx-sidebar-rule: #cbd2c5;
}
html.mcx-helpdesk[data-theme="dark"] {
  --mcx-sidebar: #18282a;
  --mcx-sidebar-rule: #415859;
}
.mcx-helpdesk .bg-surface-sidebar {
  background-color: var(--mcx-sidebar);
  border-color: var(--mcx-sidebar-rule);
}
.mcx-client-page {
  --mcx-canvas: #f6f3ec;
  --mcx-panel: #fffdf8;
  --mcx-rule: #dbd5c8;
  --mcx-link: #13484c;
  --mcx-hero: #123237;
  --mcx-hero-end: #1e4749;
  --mcx-on-hero: #fffcf3;
  --mcx-on-hero-muted: #d4e6e2;
  --mcx-accent: #f6d59a;
  background: var(--mcx-canvas);
}
[data-theme="dark"] .mcx-client-page {
  --mcx-canvas: #141e22;
  --mcx-panel: #1c2a2e;
  --mcx-rule: #465b60;
  --mcx-link: #a9e4dc;
}
.mcx-client-hero {
  background: linear-gradient(120deg, var(--mcx-hero), var(--mcx-hero-end));
  color: var(--mcx-on-hero);
  padding: clamp(1.25rem, 4vw, 2.75rem);
  border-radius: 1.125rem;
}
.mcx-client-hero h1 {
  margin: .35rem 0 .65rem;
  font: 500 clamp(1.9rem, 4vw, 3.25rem)/1.1 Georgia, serif;
  letter-spacing: -.025em;
}
.mcx-client-hero p {
  color: var(--mcx-on-hero-muted);
  max-width: 60ch;
  line-height: 1.55;
}
.mcx-client-hero .mcx-client-role { color: var(--mcx-accent); font-weight: 600; }
.mcx-client-card, .mcx-client-tools a {
  border: 1px solid var(--mcx-rule);
  border-radius: .75rem;
  background: var(--mcx-panel);
}
.mcx-client-cta, .mcx-client-link, .mcx-client-tools a {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  min-height: 44px;
  font-weight: 600;
}
.mcx-client-link { color: var(--mcx-link); margin-top: auto; align-self: flex-start; }
.mcx-client-cta, .mcx-client-tools a { padding: .5rem .9rem; }
.mcx-client-cta { border-radius: .65rem; background: var(--mcx-accent); color: var(--mcx-hero); }
.mcx-client-page a:hover { text-decoration: underline; }
.mcx-client-page a:focus-visible { outline: 2px solid currentColor; outline-offset: 3px; }
.mcx-client-hero a:focus-visible { outline-color: var(--mcx-accent); }
</style>

<style>
html.mcx-tickets {
  --mcx-ticket-canvas: #f6f3ec;
  --mcx-ticket-panel: #fffdf8;
  --mcx-ticket-line: #d8d5c8;
  --mcx-ticket-accent: #13484c;
  --mcx-ticket-hover: #e8efe8;
}
html.mcx-tickets[data-theme="dark"] {
  --mcx-ticket-canvas: #141e22;
  --mcx-ticket-panel: #1c2a2e;
  --mcx-ticket-line: #465b60;
  --mcx-ticket-accent: #a9e4dc;
  --mcx-ticket-hover: #25383b;
}
.mcx-tickets #app {
  --surface-base: var(--mcx-ticket-panel);
  --surface-gray-1: var(--mcx-ticket-canvas);
}
.mcx-ticket-list #app {
  --surface-gray-2: var(--mcx-ticket-hover);
}
.mcx-tickets #app-header {
  background-color: var(--mcx-ticket-panel);
  border-bottom: 2px solid var(--mcx-ticket-line);
}
.mcx-tickets #app-header :is(a, button):focus-visible,
.mcx-ticket-list .list-rows a:focus-visible {
  outline: 2px solid var(--mcx-ticket-accent);
  outline-offset: -2px;
}
.mcx-tickets [data-slot="list-header"] {
  background-color: var(--mcx-ticket-hover);
  color: var(--mcx-ticket-accent);
}
.mcx-ticket-list .list-rows a:hover {
  background-color: var(--mcx-ticket-hover);
}
.mcx-ticket-activity { background-color: var(--mcx-ticket-canvas); }
.mcx-ticket-tools { background-color: var(--mcx-ticket-panel); }
.mcx-ticket-tools, .mcx-ticket-tabs { border-color: var(--mcx-ticket-line); }
.mcx-ticket-tabs { background-color: var(--mcx-ticket-panel); }
</style>
