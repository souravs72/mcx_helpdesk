import { createResource } from "frappe-ui";

export interface Entry {
	name: string;
	slug: string;
	label: string;
	single: boolean;
}

export const directory = createResource({
	url: "mcx_helpdesk.api.workspace.get_directory",
	method: "GET",
});

export function loadDirectory() {
	if (!directory.fetched && !directory.loading) return directory.fetch();
	return directory.promise;
}

export function destination(href: string) {
	if (href.startsWith("/helpdesk/")) return href.slice("/helpdesk".length);
	if (href === "/app/mcx-mis-catalogue") return "/reports";
	if (href === "/app/mcx-role-hub") return "/operations";
	if (href.startsWith("/app/query-report/"))
		return href.replace("/app/query-report/", "/reports/");
	return href.replace(/^\/app\//, "/records/");
}
