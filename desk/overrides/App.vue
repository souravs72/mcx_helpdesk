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
.mcx-client-page {
  --mcx-canvas: var(--surface-gray-1);
  --mcx-panel: var(--surface-base);
  --mcx-rule: var(--outline-gray-2);
  --mcx-link: #44317e;
  --mcx-hero: #1b142e;
  --mcx-accent: #f0d5a3;
  background: var(--mcx-canvas);
}
[data-theme="dark"] .mcx-client-page {
  --mcx-link: #d7c8ff;
}
.mcx-client-hero {
  padding: 1rem 0;
  border-bottom: 1px solid var(--mcx-rule);
  color: var(--ink-gray-9);
}
.mcx-client-hero h1 {
  margin: .25rem 0 .4rem;
  font-size: 1.5rem;
  font-weight: 650;
  line-height: 1.2;
}
.mcx-client-hero p {
  color: var(--ink-gray-7);
  max-width: 65ch;
}
.mcx-client-hero .mcx-client-role { color: var(--mcx-link); font-weight: 600; }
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
  --mcx-ticket-canvas: var(--surface-gray-1);
  --mcx-ticket-panel: var(--surface-base);
  --mcx-ticket-line: var(--outline-gray-2);
  --mcx-ticket-accent: #44317e;
  --mcx-ticket-hover: var(--surface-gray-2);
}
html.mcx-tickets[data-theme="dark"] {
  --mcx-ticket-canvas: var(--surface-gray-1);
  --mcx-ticket-panel: var(--surface-base);
  --mcx-ticket-line: var(--outline-gray-2);
  --mcx-ticket-accent: #d7c8ff;
  --mcx-ticket-hover: var(--surface-gray-2);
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
