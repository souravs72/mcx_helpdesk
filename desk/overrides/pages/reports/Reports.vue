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

    <main class="mcx-client-page flex-1 overflow-y-auto px-4 py-6 sm:px-8 lg:px-10">
      <div class="mx-auto max-w-7xl">
        <header class="mcx-client-hero mb-7">
          <h1>{{ __("Reports") }}</h1>
          <p>{{ __("Open a report to filter, analyze or export the data available to your role.") }}</p>
        </header>

      <div v-if="catalogue.loading" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        <div v-for="n in 9" :key="n" class="h-36 rounded-xl bg-surface-base border border-outline-gray-1 animate-pulse" />
      </div>

      <div v-else-if="catalogue.error" role="alert" class="rounded-lg border border-outline-gray-2 bg-surface-base p-5">
        <p class="mb-3 text-sm text-ink-gray-8">{{ __("Reports could not be loaded. Check your access and retry.") }}</p>
        <Button :label="__('Retry')" @click="catalogue.reload()" />
      </div>
      <p v-else-if="!misItems.length && !helpdeskItems.length" role="status" class="text-sm text-ink-gray-6">{{ __("No reports are available for your role.") }}</p>
      <template v-else>
        <section v-if="misItems.length" class="mb-8">
          <h2 class="text-sm font-semibold text-ink-gray-8 mb-3">{{ __("MIS Reports") }}</h2>
          <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            <button
              v-for="item in misItems"
              :key="item.name"
              type="button"
              class="mcx-client-card focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 text-left rounded-xl border bg-surface-base p-5 flex flex-col gap-2 transition-shadow border-outline-gray-1 hover:border-outline-gray-3 hover:bg-surface-gray-1"
              @click="openReport(item)"
            >
              <div class="text-sm font-semibold text-ink-gray-9 leading-snug">{{ item.name }}</div>
              <div class="text-xs text-ink-gray-6 leading-relaxed flex-1">{{ item.content }}</div>
              <span class="mcx-client-link">{{ __("Open report") }} <span aria-hidden="true">→</span></span>
            </button>
          </div>
        </section>

        <section v-if="helpdeskItems.length">
          <h2 class="text-sm font-semibold text-ink-gray-8 mb-1">{{ __("Helpdesk Analytics") }}</h2>
          <p class="text-xs text-ink-gray-6 mb-3">
            {{ __("Explore ticket types, first response, support hours and knowledge-base search.") }}
          </p>
          <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            <button
              v-for="item in helpdeskItems"
              :key="item.name"
              type="button"
              class="mcx-client-card focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 text-left rounded-xl border bg-surface-base p-5 flex flex-col gap-2 transition-shadow border-outline-gray-1 hover:shadow-md hover:border-outline-gray-3 cursor-pointer"
              @click="openReport(item)"
            >
              <div class="text-sm font-semibold text-ink-gray-9 leading-snug">{{ item.name }}</div>
              <div class="text-xs text-ink-gray-6 leading-relaxed flex-1">{{ item.content }}</div>
              <span class="mcx-client-link">{{ __("Open report") }} <span aria-hidden="true">→</span></span>
            </button>
          </div>
        </section>
      </template>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from "vue-router";
import { computed } from "vue";
import { Button } from "frappe-ui";
import { directory as catalogue, loadDirectory } from "@/pages/records/directory";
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

loadDirectory();

const misItems = computed(() =>
  ((catalogue.data?.reports || []) as CatalogueItem[]).filter((item) => item.section !== "helpdesk" && item.available && item.url)
);
const helpdeskItems = computed(() =>
  ((catalogue.data?.reports || []) as CatalogueItem[]).filter((item) => item.section === "helpdesk" && item.available)
);

const router = useRouter();
function openReport(item: CatalogueItem) {
  if (!item.available || !item.url) return;
  router.push({ name: "Reports", params: { report: item.name } });
}
</script>
