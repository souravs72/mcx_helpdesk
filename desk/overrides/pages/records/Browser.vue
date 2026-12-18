<template>
	<DeskView v-if="$route.params.report || $route.params.slug" />
	<Reports v-else-if="$route.name === 'Reports'" />
	<Records v-else />
</template>

<script setup lang="ts">
import DeskView from "@/pages/records/DeskView.vue";
import Records from "@/pages/records/Records.vue";
import Reports from "@/pages/reports/Reports.vue";
</script>
