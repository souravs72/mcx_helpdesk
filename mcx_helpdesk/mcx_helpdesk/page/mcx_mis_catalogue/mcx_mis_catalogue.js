frappe.pages["mcx-mis-catalogue"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("MCX MIS Catalogue"),
		single_column: true,
	});
	const body = $("<main class='mcx-mis-catalogue'>").appendTo(page.main);
	page.set_primary_action(__("Refresh"), loadCatalogue, "refresh");
	if (frappe.model.can_read("Report")) page.add_menu_item(__("Open Report Builder"), () => frappe.set_route("List", "Report"));
	if (frappe.model.can_read("Auto Email Report")) {
		page.add_menu_item(__("Scheduled Reports"), () => frappe.set_route("List", "Auto Email Report"));
	}
	loadCatalogue();

	function loadCatalogue() {
		body.html(`<p class="text-muted" role="status">${__("Loading report catalogue…")}</p>`);
		frappe.call({
			type: "GET",
			method: "mcx_helpdesk.api.reports.get_mis_catalogue",
			callback: (response) => renderCatalogue(response.message || []),
			error: () => {
				body.html(`<section class="alert alert-danger" role="alert"><p>${__("The catalogue could not be loaded. Check your access and retry.")}</p><button class="btn btn-default mcx-mis-retry">${__("Retry")}</button></section>`);
			},
		});
	}

	body.on("click", ".mcx-mis-retry", loadCatalogue);
	body.on("click", ".mcx-mis-open", (event) => {
		const report = event.currentTarget.dataset.report;
		if (report) frappe.set_route("query-report", report);
	});

	function renderCatalogue(items) {
		if (!items.length) {
			body.html(`<p class="text-muted" role="status">${__("No reports are available for your role.")}</p>`);
			return;
		}
		const sections = [
			["mis", __("SOW MIS Reports")],
			["helpdesk", __("Helpdesk Reports")],
		];
		body.html(`<p class="text-muted">${__("Choose a report to open it. Unavailable SOW items remain listed so demo coverage is clear.")}</p>${sections.map(([key, title]) => {
			const rows = items.filter((item) => item.section === key);
			if (!rows.length) return "";
			return `<section class="mb-5" aria-labelledby="mcx-mis-${key}"><h2 id="mcx-mis-${key}">${esc(title)}</h2><div class="row">${rows.map(renderCard).join("")}</div></section>`;
		}).join("")}`);
	}

	function renderCard(item) {
		const number = item.sow_no ? `<span class="text-muted">${__("SOW {0}", [item.sow_no])}</span>` : `<span class="text-muted">${__("Helpdesk")}</span>`;
		const action = item.available
			? `<button type="button" class="btn btn-primary btn-sm mcx-mis-open" data-report="${esc(item.name)}">${__("Open report")}</button>`
			: `<span class="text-muted" role="status">${__("Unavailable in this demo")}</span>`;
		return `<div class="col-sm-6 col-lg-4 mb-3"><article class="card h-100"><div class="card-body"><div class="small mb-2">${number}</div><h3 class="h5">${esc(item.name)}</h3><p>${esc(item.content)}</p><p class="text-muted small"><strong>${__("Primary users")}:</strong> ${esc(item.users)}</p>${action}</div></article></div>`;
	}

	function esc(value) {
		return frappe.utils.escape_html(String(value ?? ""));
	}
};
