<template>
  <div class="mcx-client-page flex min-h-0 flex-1 flex-col">
    <header class="mcx-client-hero mx-4 my-4 sm:mx-6">
      <h1>{{ __("Customer directory") }}</h1>
      <p>{{ __("Find an organization by name, domain, or sales owner. Open its record to see the associated contacts and tickets.") }}</p>
    </header>
    <Customers class="min-h-0 flex-1" />
  </div>
</template>

<script setup lang="ts">
import Customers from "@/pages/customer/Customers.vue";
import { __ } from "@/translation";
</script>
