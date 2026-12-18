<template>
  <div class="mcx-client-page flex min-h-0 flex-1 flex-col overflow-auto">
    <header class="mcx-client-hero mcx-workspace-hero mx-4 my-4 shrink-0 sm:mx-6">
      <h1>{{ title }}</h1>
      <p>{{ description }}</p>
    </header>
    <component :is="page" class="min-h-0 flex-1" />
  </div>
</template>

<script setup lang="ts">
import type { Component } from "vue";

defineProps<{ page: Component; title: string; description: string }>();
</script>
