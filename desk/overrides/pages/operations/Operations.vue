<template>
  <div class="flex h-full min-w-0 flex-col">
    <LayoutHeader><template #left-header><span class="text-base font-semibold text-ink-gray-9">{{ __("Workspace") }}</span></template></LayoutHeader>
    <main class="mcx-client-page flex-1 overflow-y-auto px-4 py-6 sm:px-8 lg:px-10">
      <div class="mx-auto max-w-7xl">
        <header class="mcx-client-hero mb-6 flex flex-wrap items-end justify-between gap-5">
          <div>
            <p v-if="hub.data?.role_label" class="mcx-client-role">{{ hub.data.role_label }}</p>
            <h1>{{ __("Service desk workspace") }}</h1>
            <p>{{ __("Open your ticket queue, review service performance, or manage your team’s workflows.") }}</p>
          </div>
          <a v-if="hub.data?.walkthrough" :href="hub.data.walkthrough" class="mcx-client-cta">{{ __("Demo walkthrough") }} <span aria-hidden="true">↗︎</span></a>
        </header>
        <nav aria-label="Helpdesk tools" class="mcx-client-tools mb-7 flex flex-wrap gap-2">
          <RouterLink :to="{ name: 'Home' }">{{ __("My activity") }}</RouterLink>
          <RouterLink :to="{ name: 'Dashboard' }">{{ __("Dashboard") }}</RouterLink>
          <RouterLink :to="{ name: 'CustomerList' }">{{ __("Customers") }}</RouterLink>
          <RouterLink :to="{ name: 'ContactList' }">{{ __("Contacts") }}</RouterLink>
        </nav>
      <p v-if="hub.loading" role="status" class="text-sm text-ink-gray-6">{{ __("Loading your workspace…") }}</p>
      <div v-else-if="hub.error" role="alert" class="rounded-lg border border-outline-gray-2 bg-surface-base p-5">
        <p class="mb-3 text-sm text-ink-gray-8">{{ __("Your workspace could not be loaded. Check your access and retry.") }}</p>
        <Button :label="__('Retry')" @click="hub.reload()" />
      </div>
      <p v-else-if="!hub.data?.sections?.length" role="status" class="text-sm text-ink-gray-6">{{ __("No activities are configured for your roles. Contact your administrator.") }}</p>
      <section v-for="section in hub.data?.sections || []" v-else :key="section.key" class="mb-8">
        <h2 class="mb-3 text-base font-semibold text-ink-gray-9">{{ section.label }}</h2>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          <article v-for="item in section.items" :key="item.label" class="mcx-client-card flex flex-col gap-3 p-5">
            <h3 class="text-base font-semibold text-ink-gray-9">{{ item.label }}</h3>
            <p class="text-sm text-ink-gray-7">{{ item.description }}</p>
            <RouterLink v-if="item.href.startsWith('/helpdesk/')"
              :to="item.href.slice('/helpdesk'.length)" class="mcx-client-link">
              {{ item.action_label || __("Open") }} <span aria-hidden="true">→</span>
            </RouterLink>
            <a v-else :href="item.href" class="mcx-client-link">
              {{ item.action_label || __("Open") }} <span aria-hidden="true">→</span>
            </a>
          </article>
        </div>
      </section>
      </div>
    </main>
  </div>
</template>
<script setup lang="ts">
import { RouterLink } from "vue-router";
import { Button, createResource } from "frappe-ui";
import LayoutHeader from "@/components/LayoutHeader.vue";
import { __ } from "@/translation";
const hub = createResource({ url: "mcx_helpdesk.api.role_hub.get_role_hub", method: "GET", auto: true });
</script>
