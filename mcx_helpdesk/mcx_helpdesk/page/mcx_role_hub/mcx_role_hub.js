frappe.pages["mcx-role-hub"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("MCX Role Hub"),
		single_column: true,
	});
	const body = $("<main class='mcx-role-hub'>").appendTo(page.main);
	page.set_primary_action(__("Refresh"), loadHub, "refresh");
	if (frappe.user.has_role("System Manager")) {
		page.add_menu_item(__("Configure launch links"), () => frappe.set_route("List", "MCX Navigation Item"));
	}
	loadHub();

	function loadHub() {
		body.html(`<p class="text-muted" role="status">${__("Loading your role workspace…")}</p>`);
		frappe.call({
			type: "GET",
			method: "mcx_helpdesk.api.role_hub.get_role_hub",
			callback: (response) => renderHub(response.message),
			error: () => renderError(),
		});
	}

	function renderHub(data) {
		if (!data || !data.sections) return renderError();
	if (!data.sections.length) {
		body.html(`<p class="text-muted" role="status">${__("No enabled launch links are configured for your role.")}</p>`);
		return;
	}
		const roleLabel = esc(data.role_label || __("Internal user"));
		const intro = esc(data.intro || __("Use the links below to run the MCX demo."));
		const sections = data.sections.map((section) => `<section class="mb-5" aria-labelledby="mcx-hub-${esc(section.key)}"><h2 id="mcx-hub-${esc(section.key)}">${esc(section.label)}</h2><div class="row">${section.items.map(renderItem).join("")}</div></section>`).join("");
		body.html(`<header class="mb-5"><p class="text-muted mb-1">${__("Signed-in role")}</p><h1 class="h3">${roleLabel}</h1><p>${intro}</p></header>${sections}`);
	}

	function renderItem(item) {
		const action = item.href
			? `<a class="btn btn-primary btn-sm" href="${esc(item.href)}">${esc(item.action_label || __("Open"))}</a>`
			: `<span class="text-muted" role="status">${__("Configured in this demo")}</span>`;
		return `<div class="col-sm-6 col-lg-4 mb-3"><article class="card h-100"><div class="card-body"><h3 class="h5">${esc(item.label)}</h3><p>${esc(item.description)}</p><p class="text-muted small"><strong>${__("Your activity")}:</strong> ${esc(item.activity)}</p>${action}</div></article></div>`;
	}

	function renderError() {
		body.html(`<section class="alert alert-danger" role="alert"><p>${__("Your role workspace could not be loaded. Check your access and retry.")}</p><button type="button" class="btn btn-default mcx-role-hub-retry">${__("Retry")}</button></section>`);
		body.find(".mcx-role-hub-retry").on("click", loadHub);
	}

	function esc(value) {
		return frappe.utils.escape_html(String(value ?? ""));
	}
};
