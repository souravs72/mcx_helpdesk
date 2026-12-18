<template>
  <div class="flex flex-col h-full">
    <LayoutHeader>
      <template #left-header>
        <div class="text-base font-semibold text-ink-gray-9 flex items-center gap-2">
          <LucideClipboardList class="size-4 text-ink-gray-7" />
          <span>{{ __("Reports") }}</span>
        </div>
      </template>
    </LayoutHeader>

    <main class="flex-1 overflow-y-auto px-4 py-6 sm:px-8 lg:px-10">
      <div class="mx-auto max-w-7xl">
        <header class="mb-7 rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-5 sm:p-8">
          <p class="text-sm font-medium text-ink-gray-7">{{ __("Helpdesk") }}</p>
          <h1 class="my-2 text-3xl font-semibold text-ink-gray-9">{{ __("Reports") }}</h1>
          <p class="max-w-prose text-sm text-ink-gray-7">{{ __("Open a report to filter, analyze or export the data available to your role.") }}</p>
        </header>

      <div v-if="catalogue.loading" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        <div v-for="n in 9" :key="n" class="h-36 rounded-xl bg-surface-base border border-outline-gray-1 animate-pulse" />
      </div>

      <div v-else-if="catalogue.error" role="alert" class="rounded-lg border border-outline-gray-2 bg-surface-base p-5">
        <p class="mb-3 text-sm text-ink-gray-8">{{ __("Reports could not be loaded. Check your access and retry.") }}</p>
        <Button :label="__('Retry')" @click="catalogue.reload()" />
      </div>
      <p v-else-if="!catalogue.data?.length" role="status" class="text-sm text-ink-gray-6">{{ __("No reports are available for your role.") }}</p>
      <template v-else>
        <section class="mb-8">
          <h2 class="text-sm font-semibold text-ink-gray-8 mb-3">{{ __("MIS Reports") }}</h2>
          <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            <button
              v-for="item in misItems"
              :key="item.name"
              type="button"
              class="focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 text-left rounded-xl border bg-surface-base p-5 flex flex-col gap-2 transition-shadow"
              :class="item.available
                ? 'border-outline-gray-1 hover:shadow-md hover:border-outline-gray-3 cursor-pointer'
                : 'border-outline-gray-1 opacity-60 cursor-default'"
              :disabled="!item.available"
              @click="openReport(item)"
            >
              <div class="flex items-start justify-between gap-2">
                <span class="text-xs font-semibold tabular-nums" >{{ item.sow_no }}</span>
                <span
                  class="text-[11px] font-semibold px-2 py-0.5 rounded-full"
                  :class="item.available ? 'bg-surface-gray-2 text-ink-gray-9' : 'bg-surface-gray-1 text-ink-gray-6'"
                >
                  {{ item.available ? __("Ready") : __("Unavailable") }}
                </span>
              </div>
              <div class="text-sm font-semibold text-ink-gray-9 leading-snug">{{ item.name }}</div>
              <div class="text-xs text-ink-gray-6 leading-relaxed flex-1">{{ item.content }}</div>
              <div class="text-[11px] text-ink-gray-5">{{ item.users }}</div>
            </button>
          </div>
        </section>

        <section>
          <h2 class="text-sm font-semibold text-ink-gray-8 mb-1">{{ __("Helpdesk Analytics") }}</h2>
          <p class="text-xs text-ink-gray-6 mb-3">
            {{ __("Explore ticket types, first response, support hours and knowledge-base search.") }}
          </p>
          <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            <button
              v-for="item in helpdeskItems"
              :key="item.name"
              type="button"
              class="focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 text-left rounded-xl border bg-surface-base p-5 flex flex-col gap-2 transition-shadow border-outline-gray-1 hover:shadow-md hover:border-outline-gray-3 cursor-pointer"
              @click="openReport(item)"
            >
              <div class="flex items-start justify-between gap-2">
                <span class="text-[11px] font-semibold px-2 py-0.5 rounded-full" >
                  {{ __("Helpdesk") }}
                </span>
                <span class="text-[11px] font-semibold px-2 py-0.5 rounded-full" >
                  {{ __("Ready") }}
                </span>
              </div>
              <div class="text-sm font-semibold text-ink-gray-9 leading-snug">{{ item.name }}</div>
              <div class="text-xs text-ink-gray-6 leading-relaxed flex-1">{{ item.content }}</div>
              <div class="text-[11px] text-ink-gray-5">{{ item.users }}</div>
            </button>
          </div>
        </section>
      </template>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { Button, createResource } from "frappe-ui";
import LayoutHeader from "@/components/LayoutHeader.vue";
import { __ } from "@/translation";
import LucideClipboardList from "~icons/lucide/clipboard-list";

type CatalogueItem = {
  name: string;
  section?: string;
  sow_no?: number | null;
  content?: string;
  users?: string;
  available?: boolean;
  url?: string;
};

const catalogue = createResource({
  url: "mcx_helpdesk.api.reports.get_mis_catalogue",
  method: "GET",
  auto: true,

});

const misItems = computed(() =>
  ((catalogue.data || []) as CatalogueItem[]).filter((item) => item.section !== "helpdesk")
);
const helpdeskItems = computed(() =>
  ((catalogue.data || []) as CatalogueItem[]).filter((item) => item.section === "helpdesk" && item.available)
);

function openReport(item: CatalogueItem) {
  if (!item.available || !item.url) return;
  window.open(item.url, "_blank", "noopener");
}
</script>
