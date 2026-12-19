<template>
	<div class="flex h-full min-w-0 flex-col">
		<LayoutHeader>
			<template #left-header>
				<RouterLink
					:to="{ name: parent }"
					class="flex items-center gap-2 text-sm font-medium text-ink-gray-8 hover:underline"
				>
					<ArrowLeft class="size-4" />{{ label }}
				</RouterLink>
			</template>
		</LayoutHeader>
		<main class="relative min-h-0 flex-1">
			<div v-if="directory.error || failed" role="alert" class="p-6">
				{{ __("This view could not be loaded.") }}
				<Button :label="__('Retry')" @click="retry" />
			</div>
			<p v-else-if="!directory.loading && !source" role="alert" class="p-6">
				{{ __("This view is unavailable for your role.") }}
			</p>
			<form
				v-else-if="source && (needMember || needDates)"
				class="mx-auto mt-8 flex max-w-md flex-col gap-4 p-6"
				@submit.prevent="applyFilters"
			>
				<h1 class="text-xl font-semibold text-ink-gray-9">{{ title }}</h1>
				<Link
					v-if="needMember"
					v-model="customer"
					doctype="HD Customer"
					:label="__('Member')"
					:placeholder="__('Select a member')"
				/>
				<template v-else>
					<label
						>{{ __("From date") }}
						<input type="date" v-model="fromDate" required
					/></label>
					<label
						>{{ __("To date") }}
						<input type="date" v-model="toDate" :min="fromDate" required
					/></label>
				</template>
				<Button
					type="submit"
					:disabled="needMember && !customer"
					variant="solid"
					:label="__('Open report')"
				/>
			</form>
			<template v-else>
				<p
					v-if="!ready"
					role="status"
					class="absolute p-6 text-sm text-ink-gray-7"
				>
					{{ __("Loading…") }}
				</p>
				<iframe
					v-if="source"
					ref="frame"
					:src="source"
					:title="title"
					:class="{ invisible: !ready }"
					class="h-full w-full border-0"
					@load="onLoad"
					@error="failed = true"
				/>
			</template>
		</main>
	</div>
</template>
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import {
	onBeforeRouteLeave,
	onBeforeRouteUpdate,
	useRoute,
	useRouter,
} from "vue-router";
import { Button } from "frappe-ui";
import { useAuthStore } from "@/stores/auth";
import Link from "@/components/frappe-ui/Link.vue";
import LayoutHeader from "@/components/LayoutHeader.vue";
import ArrowLeft from "~icons/lucide/arrow-left";
import { __ } from "@/translation";
import {
	destination,
	directory,
	loadDirectory,
	type Entry,
} from "@/pages/records/directory";

loadDirectory();
const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const frame = ref<HTMLIFrameElement>();
const ready = ref(false);
const failed = ref(false);
const source = ref("");
const parent = computed(() =>
	route.params.report
		? "Reports"
		: directory.data?.records?.some(
				(row: Entry) => row.slug === route.params.slug
		  )
		? "MCXRecords"
		: "MCXOperations"
);
const label = computed(() =>
	parent.value === "Reports"
		? __("Reports")
		: parent.value === "MCXRecords"
		? __("Records")
		: __("Workspace")
);
const title = computed(() =>
	String(route.params.report || route.params.document || route.params.slug)
);
const customer = ref("");
const fromDate = ref("");
const toDate = ref("");
const needMember = computed(
	() => route.params.report === "Member 360 History" && !route.query.customer
);
const needDates = computed(
	() =>
		route.params.report === "Ticket Summary" &&
		(!route.query.from_date || !route.query.to_date)
);
function applyFilters() {
	const filters = needMember.value
		? { customer: customer.value }
		: { from_date: fromDate.value, to_date: toDate.value };
	router.replace({ path: route.path, query: { ...route.query, ...filters } });
}

function canLeave() {
	if (!frame.value?.contentDocument) return true;
	const desk = frame.value?.contentWindow as
		| (Window & { cur_frm?: { is_dirty: () => boolean } })
		| undefined;
	return (
		!desk?.document.body.dataset.route?.startsWith("Form/") ||
		!desk.cur_frm?.is_dirty() ||
		window.confirm(__("Discard unsaved changes?"))
	);
}
onBeforeRouteLeave(canLeave);
onBeforeRouteUpdate((to) => to.fullPath === synced || canLeave());

let observer: MutationObserver | undefined;
let synced = "";

function retry() {
	failed.value = false;
	if (directory.error) directory.reload();
}

function deskPath() {
	const data = directory.data;
	if (!data?.internal) return "";
	const { report, slug, document: id } = route.params;
	if (report && data.reports.some((row: Entry) => row.name === report))
		return "/desk/query-report/" + encodeURIComponent(String(report));
	if (typeof slug !== "string" || !/^[a-z0-9_-]+$/.test(slug)) return "";
	const entry = data.records.find((row: Entry) => row.slug === slug);
	if (!entry && !data.links.includes("/app/" + slug)) return "";
	if (id && (entry?.single || id === "." || id === "..")) return "";
	return "/desk/" + slug + (id ? "/" + encodeURIComponent(String(id)) : "");
}

watch(
	[() => route.fullPath, () => directory.data],
	() => {
		if (synced === route.fullPath) return;
		observer?.disconnect();
		failed.value = ready.value = false;
		const path = deskPath();
		source.value = path && path + route.fullPath.slice(route.path.length);
	},
	{ immediate: true }
);

function onLoad() {
	observer?.disconnect();
	const doc = frame.value?.contentDocument;
	if (!doc || !doc.body) {
		failed.value = true;
		return;
	}
	const { pathname, search } = doc.location;
	if (
		pathname.startsWith("/helpdesk/") ||
		pathname.startsWith("/help/") ||
		pathname === "/login"
	) {
		window.location.replace(pathname + search);
		return;
	}
	if (!/^\/(desk|app)(\/|$)/.test(pathname)) {
		failed.value = true;
		return;
	}
	// Impersonation replaces the whole session, including the outer sidebar.
	const session = new URLSearchParams(
		document.cookie.split("; ").join("&")
	).get("user_id");
	if (session && session !== window.session_user) {
		const target = pathname.replace(
			/^\/(?:app|desk)\/(?:mcx-helpdesk\/)?/,
			"/app/"
		);
		window.location.replace("/helpdesk" + destination(target) + search);
		return;
	}
	doc.addEventListener(
		"click",
		(event) => {
			const target = event.target as Element;
			if (target.closest("body.mobile-nav-title .navbar-breadcrumbs li:last-child")) {
				event.preventDefault();
				event.stopPropagation();
				return;
			}
			const a = target.closest("a");
			if (
				!a ||
				a.origin !== location.origin ||
				event.ctrlKey ||
				event.metaKey ||
				event.shiftKey
			)
				return;
			const ticket = a.pathname.match(/^\/(?:app|desk)\/(?:[^/]+\/)?hd-ticket\/([^/]+)$/);
			if (ticket && auth.isAgent) {
				event.preventDefault();
				event.stopPropagation();
				router.push("/tickets/" + ticket[1]);
				return;
			}
			const href = a.pathname.replace(/^\/desk\//, "/app/");
			if (
				href.startsWith("/helpdesk/") ||
				href === "/app/mcx-role-hub" ||
				href.startsWith("/app/query-report/") ||
				directory.data.links.includes(href)
			) {
				event.preventDefault();
				event.stopPropagation();
				router.push(destination(href) + a.search);
			}
		},
		true
	);
	const style = doc.createElement("style");
	style.textContent = `
    .body-sidebar-container, .body-sidebar, .sidebar-toggle-btn, .desk-dock, .dock-container,
    .sidebar-collapse-arrow, frappe-mobile-nav.desk-mobile-nav { display:none !important }
    body.has-mobile-nav { --desk-mobile-nav-height: 0px }
    body.mobile-nav-title .navbar-breadcrumbs li:last-child { cursor:default !important }
    body.mobile-nav-title .navbar-breadcrumbs li:last-child::after { display:none !important }
    .page-head { border-bottom:1px solid var(--border-color) }
    .page-container .page-title { min-width:0 }
    body[data-route="query-report/Ticket Volume and Trend"] .chart-container .dataset-0 .line-graph-path { stroke:var(--purple-600, var(--ink-gray-8)) !important }
  `;
	doc.head.append(style);
	ready.value = true;
	// Native Desk owns document navigation and history. Mirror the active document
	// without remounting the form or dropping its unsaved state.
	function sync() {
		const [kind, name, ...parts] = doc!.body.dataset.route?.split("/") || [];
		if (
			kind === "query-report" &&
			name === route.params.report &&
			doc!.location.search
		) {
			const next = router.resolve(route.path + doc!.location.search).fullPath;
			if (next !== route.fullPath) mirror(next);
			return;
		}
		const entry = directory.data.records.find(
			(row: Entry) => row.name === name
		);
		if (!name || !["List", "Form"].includes(kind)) return;
		// Configured workspace links also include native DocTypes such as Report.
		const slug = entry?.slug ?? name.toLowerCase().replace(/[ _]/g, "-");
		if (!entry && !directory.data.links.includes("/app/" + slug)) return;
		const id = kind === "Form" && !entry?.single ? parts.join("/") : "";
		const path = "/records/" + slug + (id ? "/" + encodeURIComponent(id) : "");
		if (route.path === path) return;
		mirror(path);
	}
	function mirror(path: string) {
		synced = path;
		router.replace(path).finally(() => {
			synced = "";
		});
	}
	// Chromium emits this for replaceState as report filters change.
	const navigation = (doc.defaultView as Window & { navigation?: EventTarget })
		.navigation;
	navigation?.addEventListener("currententrychange", sync);
	observer = new MutationObserver(sync);
	observer.observe(doc.body, {
		attributes: true,
		attributeFilter: ["data-route"],
	});
	sync();
}
onBeforeUnmount(() => observer?.disconnect());
</script>
