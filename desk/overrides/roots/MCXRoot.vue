<template>
	<AgentRoot v-if="auth.hasDeskAccess" />
	<div v-else class="flex h-screen flex-col md:flex-row">
		<aside
			class="flex flex-wrap items-center gap-2 border-b bg-surface-gray-1 p-2 md:w-56 md:flex-col md:items-stretch md:border-r"
		>
			<strong class="px-3 py-3 text-ink-gray-9">{{ auth.userName }}</strong>
			<template v-for="item in agentPortalSidebarOptions" :key="item.to">
				<RouterLink
					v-if="visible(item.to)"
					:to="{ name: item.to }"
					class="flex items-center gap-2 rounded-lg px-3 text-sm text-ink-gray-8 hover:bg-surface-gray-2"
					style="min-height: 44px"
					:class="{
						'bg-surface-base shadow-sm':
							($route.meta.parent || $route.name) === item.to,
					}"
				>
					<component :is="item.icon" class="size-4" />{{ item.label }}
				</RouterLink>
			</template>
			<Button
				class="md:mt-auto"
				:label="__('Log out')"
				@click="auth.logout()"
			/>
		</aside>
		<div class="flex min-h-0 min-w-0 flex-1 flex-col">
			<div id="app-header" class="border-b"></div>
			<router-view class="min-h-0 flex-1" />
		</div>
	</div>
</template>
<script setup lang="ts">
import { watch } from "vue";
import { showHelpModal } from "@framework/ui";
import { Button } from "frappe-ui";
import { useAuthStore } from "@/stores/auth";
import { agentPortalSidebarOptions } from "@/components/layouts/layoutSettings";
import { directory } from "@/pages/records/directory";
import { __ } from "@/translation";
import AgentRoot from "@/roots/AgentRoot.vue";

const auth = useAuthStore();
// Keep setup available via Continue without opening it over a deep link.
if (window.apps?.includes("mcx_helpdesk") && auth.isManager) {
	watch(
		showHelpModal,
		() => {
			showHelpModal.value = false;
		},
		{ once: true }
	);
}
function visible(name: string) {
	return (
		name === "MCXOperations" ||
		(name === "MCXRecords" && directory.data?.records?.length) ||
		(name === "Reports" && directory.data?.reports?.length)
	);
}
</script>
