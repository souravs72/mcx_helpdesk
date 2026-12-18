<template>
  <div class="flex h-full min-w-0 flex-col">
    <LayoutHeader><template #left-header><h1 class="text-base font-semibold text-ink-gray-9">{{ __("Operations") }}</h1></template></LayoutHeader>
    <main class="flex-1 overflow-y-auto bg-surface-gray-1 p-5">
      <div class="mb-6 flex flex-wrap items-start justify-between gap-3">
        <p class="max-w-3xl text-sm text-ink-gray-6">{{ __("Your reports, service workflows and configuration, based on your access.") }}</p>
        <Button :label="__('Refresh')" :loading="hub.loading" @click="hub.reload()" />
      </div>
      <p v-if="hub.loading" role="status" class="text-sm text-ink-gray-6">{{ __("Loading your workspace…") }}</p>
      <div v-else-if="hub.error" role="alert" class="rounded-lg border border-outline-gray-2 bg-surface-white p-5">
        <p class="mb-3 text-sm text-ink-gray-8">{{ __("Your workspace could not be loaded. Check your access and retry.") }}</p>
        <Button :label="__('Retry')" @click="hub.reload()" />
      </div>
      <p v-else-if="!hub.data?.sections?.length" role="status" class="text-sm text-ink-gray-6">{{ __("No activities are configured for your roles. Contact your administrator.") }}</p>
      <section v-for="section in hub.data?.sections || []" v-else :key="section.key" class="mb-8">
        <h2 class="mb-3 text-base font-semibold text-ink-gray-9">{{ section.label }}</h2>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          <article v-for="item in section.items" :key="item.label" class="flex flex-col gap-3 rounded-lg border border-outline-gray-2 bg-surface-white p-5">
            <h3 class="text-base font-semibold text-ink-gray-9">{{ item.label }}</h3>
            <p class="text-sm text-ink-gray-7">{{ item.description }}</p>
            <p class="flex-1 text-sm text-ink-gray-6">{{ item.activity }}</p>
            <a :href="item.href" class="inline-flex min-h-11 items-center justify-center rounded border border-outline-gray-2 px-3 text-sm font-medium text-ink-gray-9 hover:bg-surface-gray-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2">{{ item.action_label || __('Open') }}</a>
          </article>
        </div>
      </section>
    </main>
  </div>
</template>
<script setup lang="ts">
import { Button, createResource } from "frappe-ui";
import LayoutHeader from "@/components/LayoutHeader.vue";
import { __ } from "@/translation";
const hub = createResource({ url: "mcx_helpdesk.api.role_hub.get_role_hub", method: "GET", auto: true });
</script>
