<template>
	<div class="flex h-full min-w-0 flex-col">
		<LayoutHeader
			><template #left-header
				><strong>{{ __("Records") }}</strong></template
			></LayoutHeader
		>
		<main
			class="mcx-client-page flex-1 overflow-y-auto px-4 py-6 sm:px-8 lg:px-10"
		>
			<div class="mx-auto max-w-5xl">
				<header
					class="mcx-client-hero mb-6 flex flex-wrap items-center justify-between gap-4"
				>
					<h1>{{ __("Records and settings") }}</h1>
					<input
						v-model.trim="search"
						type="search"
						:aria-label="__('Find a record type')"
						:placeholder="__('Find a record type')"
						class="rounded-lg border border-outline-gray-2 bg-surface-base px-4 text-sm text-ink-gray-9"
					/>
				</header>
				<p v-if="directory.loading" role="status">
					{{ __("Loading records…") }}
				</p>
				<div v-else-if="directory.error" role="alert">
					{{ __("Records could not be loaded.") }}
					<Button :label="__('Retry')" @click="directory.reload()" />
				</div>
				<p v-else-if="!matches.length" role="status">
					{{
						search
							? __("No matching record types.")
							: __("No records are available for your role.")
					}}
				</p>
				<template v-for="group in groups" :key="group.title">
					<section v-if="group.items.length" class="mb-8">
						<h2 class="mb-3 text-base font-semibold text-ink-gray-9">
							{{ group.title }}
						</h2>
						<div class="grid gap-2 md:grid-cols-2">
							<RouterLink
								v-for="entry in group.items"
								:key="entry.name"
								:to="{ name: 'MCXRecords', params: { slug: entry.slug } }"
								class="mcx-client-card flex items-center gap-3 px-4 py-3 text-sm font-medium text-ink-gray-9 hover:border-outline-gray-3"
							>
								<component
									:is="entry.single ? Settings : Files"
									class="size-4 text-ink-gray-6"
								/>
								{{ entry.label }}
								<ChevronRight class="ms-auto size-4 text-ink-gray-6" />
							</RouterLink>
						</div>
					</section>
				</template>
			</div>
		</main>
	</div>
</template>
<script setup lang="ts">
import { computed, ref } from "vue";
import { Button } from "frappe-ui";
import LayoutHeader from "@/components/LayoutHeader.vue";
import { __ } from "@/translation";
import Settings from "~icons/lucide/settings";
import Files from "~icons/lucide/files";
import ChevronRight from "~icons/lucide/chevron-right";
import {
	directory,
	loadDirectory,
	type Entry,
} from "@/pages/records/directory";

loadDirectory();
const search = ref("");
const matches = computed(() =>
	((directory.data?.records || []) as Entry[]).filter((entry) =>
		(entry.name + " " + entry.label)
			.toLowerCase()
			.includes(search.value.toLowerCase())
	)
);
const groups = computed(() => [
	{
		title: __("Records"),
		items: matches.value.filter((entry) => !entry.single),
	},
	{
		title: __("Settings"),
		items: matches.value.filter((entry) => entry.single),
	},
]);
</script>
<style scoped>
input,
a {
	min-height: 44px;
	max-width: 100%;
}
:is(input, a):focus-visible {
	outline: 2px solid var(--mcx-link);
	outline-offset: 2px;
}
</style>
