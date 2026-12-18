frappe.pages["mcx-demo-walkthrough"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("MCX Demo Walkthrough"), single_column: true });
	const body = $("<main class='mcx-console'>").appendTo(page.main);
	const hero = $("<header class='mcx-hero'>").appendTo(body);
	const heading = $("<div>").appendTo(hero);
	$("<div class='mcx-kicker'>").text(__("MCX Helpdesk showcase")).appendTo(heading);
	$("<h1>").text(__("Demo walkthrough")).appendTo(heading);
	$("<p>").text(__("Choose a role and open its sample records in order.")).appendTo(heading);
	$("<a class='btn btn-default mcx-action' href='/app/mcx-role-hub'>").text(__("Role Hub")).appendTo(hero);
	const content = $("<div>").appendTo(body);
	let current;
	let activeRole;
	let busy = false;

	function load() {
		frappe.call({
			type: "GET",
			method: "mcx_helpdesk.api.showcase.walkthrough",
			callback: ({ message }) => { current = message; render(); },
			error: () => content.empty().append($("<p role='alert'>").text(__("Could not load the walkthrough. Use Refresh to retry."))),
		});
	}

	function render() {
		content.empty();
		const role = current.sections.find((section) => section.role === activeRole) || current.sections[0];
		if (!role) {
			content.text(__("No steps are available for your roles."));
			return;
		}
		activeRole = role.role;
		renderReadiness();
		const controls = $("<div class='mcx-role-select'>").appendTo(content);
		$("<label for='mcx-demo-role'>").text(__("Walkthrough role")).appendTo(controls);
		const select = $("<select class='form-control' id='mcx-demo-role'>").appendTo(controls);
		for (const section of current.sections) $("<option>").val(section.role).text(section.role).appendTo(select);
		select.val(activeRole).on("change", () => {
			activeRole = select.val();
			render();
			content.find("#mcx-demo-role").trigger("focus");
		});
		const section = $("<section class='mcx-section'>").appendTo(content);
		$("<h2>").text(role.role).appendTo(section);
		if (current.impersonating) {
			$("<p role='status'>").text(__("You are using a demo identity. Sign out and sign back in as the presenter to choose another role.")).appendTo(section);
		}
		if (role.account) {
			const account = $("<p>").text(__("Demo account") + " · ").appendTo(section);
			$("<a>").attr("href", "/app/user/" + encodeURIComponent(role.account)).text(role.account).appendTo(account);
		}
		if (role.can_switch) {
			$("<button type='button' class='btn btn-primary mcx-action mb-4'>")
				.text(__("Switch to {0}", [role.role])).on("click", () => switchRole(role)).appendTo(section);
		}
		const list = $("<ol class='mcx-grid list-unstyled'>").appendTo(section);
		for (const [index, step] of role.steps.entries()) {
			const card = $("<li class='mcx-card'>").appendTo(list);
			$("<span class='mcx-kicker'>").text(__("Step {0}", [index + 1])).appendTo(card);
			$("<h3 class='h5'>").text(step.title).appendTo(card);
			$("<p>").text(step.description).appendTo(card);
			if (step.href) {
				$("<a class='btn btn-default mcx-action'>").attr({ href: step.href, "aria-label": step.title }).text(__("Open")).appendTo(card);
			} else {
				$("<span role='status'>").text(__("Unavailable for this role or run")).appendTo(card);
			}
		}
		if (!current.can_reset) return;
		const reset = $("<section class='mcx-section'>").appendTo(content);
		$("<h2>").text(__("Repeat the demo")).appendTo(reset);
		$("<p>").text(__("Start fresh approval, archive and hold scenarios. Previous records remain available in Desk.")).appendTo(reset);
		$("<button type='button' class='btn btn-default mcx-action'>").text(__("Start a new run")).on("click", confirmReset).appendTo(reset);
	}

	function renderReadiness() {
		if (!current.readiness?.length) return;
		const summary = $("<section class='mcx-section' aria-labelledby='mcx-readiness'>").appendTo(content);
		$("<h2 id='mcx-readiness'>").text(__("Demo readiness")).appendTo(summary);
		const items = $("<ul class='mcx-grid list-unstyled'>").appendTo(summary);
		for (const check of current.readiness) {
			const item = $("<li class='mcx-card'>").appendTo(items);
			$("<strong>").text(check.label).appendTo(item);
			$("<span>").text(check.ready ? __("Ready") : __("Start a new run")).appendTo(item);
		}
	}

	function switchRole(role) {
		if (busy) return;
		frappe.prompt(
			{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason for impersonating"), reqd: 1 },
			({ reason }) => {
				if (busy || !reason.trim()) return;
				busy = true;
				frappe.call({
					method: "frappe.core.doctype.user.user.impersonate",
					type: "POST",
					args: { user: role.account, reason: reason.trim() },
					freeze: true,
					callback: () => window.location.assign(role.steps[0]?.href || "/app/mcx-demo-walkthrough"),
					always: () => { busy = false; },
				});
			},
			__("Switch to {0}", [role.role]),
			__("Switch role")
		);
	}

	function confirmReset() {
		if (busy) return;
		frappe.confirm(__("Create three fresh sample tickets? Existing records and decisions will be preserved."), () => {
			if (busy) return;
			busy = true;
			frappe.call({
				type: "POST",
				method: "mcx_helpdesk.api.showcase.reset_run",
				args: { expected_run: current.run },
				freeze: true,
				callback: ({ message }) => {
					frappe.show_alert({ message: message.created ? __("New demo run ready.") : __("The active run was refreshed."), indicator: "green" });
					load();
				},
				always: () => { busy = false; },
			});
		});
	}

	page.set_primary_action(__("Refresh"), load, "refresh");
	load();
};
