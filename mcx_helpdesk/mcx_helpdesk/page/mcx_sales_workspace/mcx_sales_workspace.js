frappe.pages["mcx-sales-workspace"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("MCX Sales Workspace"), single_column: true });
	const body = $("<div class='mcx-sales-workspace mcx-console'>").appendTo(page.main);
	const today = frappe.datetime.get_today();
	const hasSalesRole = frappe.user.has_role(["Sales User", "Sales Manager"]);
	page.set_primary_action(__("Refresh agenda"), () => loadAgenda(body.find(".mcx-agenda-date").val()), "refresh");
	page.add_menu_item(__("Open meeting calendar"), () => frappe.set_route("List", "Event", "Calendar"));
	if (hasSalesRole) page.add_menu_item(__("Convert CRM Lead to Member"), convertLead);
	body.html(`<header class="mcx-hero"><div>
		<div class="mcx-kicker">${__("Helpdesk")}</div><h1>${__("Sales Workspace")}</h1>
		<p>${__("Manage member follow-ups, meetings and daily outcomes.")}</p></div>
		<a class="btn btn-default mcx-action" href="/app/mcx-role-hub">${__("Role Hub")}</a></header>
		<section class="mcx-section mcx-work-panel" aria-labelledby="mcx-agenda-heading">
		<div class="flex flex-wrap justify-between gap-3 items-center mb-3"><h2 id="mcx-agenda-heading">${__("Daily agenda")}</h2>
		<label class="flex items-center gap-2">${__("Date")} <input class="form-control input-sm mcx-agenda-date" type="date" value="${today}" aria-label="${__("Agenda date")}"></label></div>
		<div class="mcx-agenda-content" aria-live="polite">${__("Loading agenda…")}</div></section>
		<section class="mcx-section mcx-work-panel" aria-labelledby="mcx-members-heading"><h2 id="mcx-members-heading">${__("My members")}</h2>
		<div class="mcx-members-content" aria-live="polite">${__("Loading members…")}</div><div class="mcx-member-tickets" aria-live="polite"></div></section>
		<section class="mcx-section mcx-work-panel mcx-team-section hidden" aria-labelledby="mcx-team-heading"><h2 id="mcx-team-heading">${__("Team outcomes")}</h2><div class="mcx-team-content" aria-live="polite"></div></section>`);
	body.on("change", ".mcx-agenda-date", (event) => loadAgenda(event.currentTarget.value));
	body.on("click", ".mcx-agenda-outcome", (event) => updateOutcome(event.currentTarget));
	body.on("click", ".mcx-member-link", (event) => loadMemberTickets(event.currentTarget.dataset.name));
	body.on("click", ".mcx-ticket-note", (event) => openTicketNotes(event.currentTarget.dataset.ticket, event.currentTarget.dataset.subject));
	loadAgenda(today);
	if (hasSalesRole) loadMembers();
	else {
		body.find(".mcx-members-content").closest("section").remove();
		body.find(".mcx-agenda-content").remove();
		body.find("#mcx-agenda-heading").text(__("Team agenda"));
	}
	if (isSupervisor()) body.find(".mcx-team-section").removeClass("hidden");

	function loadAgenda(date) {
		if (!date) return;
		if (!hasSalesRole) return loadTeam(date);
		body.find(".mcx-agenda-content").text(__("Loading agenda…"));
		frappe.call({ method: "mcx_helpdesk.api.sales_workspace.open_daily_agenda", args: { agenda_date: date }, freeze: true,
			callback: (r) => { if (r.message) renderAgenda(r.message); loadTeam(date); },
			error: () => body.find(".mcx-agenda-content").text(__("Agenda could not be loaded. Check your access and try again.")) });
	}
	function renderAgenda(agenda) {
		const items = (agenda.items || []).filter((item) => item.is_active);
		if (!items.length) return body.find(".mcx-agenda-content").html(`<p class="text-muted">${__("No due tickets, assigned tasks, or meetings for this date.")}</p>`);
		const rows = items.map((item) => {
			const title = esc(item.source_doctype === "HD Ticket"
				? item.title.replace(/^None: /, __("SLA due") + ": ")
				: item.title);
			return `<tr><td>${title}<div class="text-muted small">${esc(item.source_doctype)} · ${esc(item.source_name)}</div></td>
			<td>${item.due_at ? esc(frappe.datetime.str_to_user(item.due_at)) : __("No due time")}</td><td>${esc(item.priority || "Medium")}</td><td>${esc(item.outcome || "Pending")}</td>
			<td><button class="btn btn-default mcx-action mcx-agenda-outcome" data-agenda="${esc(agenda.name)}" data-item="${esc(item.name)}" aria-label="${__("Record outcome for")} ${title}">${__("Record outcome")}</button></td></tr>`;
		}).join("");
		body.find(".mcx-agenda-content").html(`<div class="table-responsive"><table class="table table-bordered"><thead><tr><th>${__("Agenda item")}</th><th>${__("Due")}</th><th>${__("Priority")}</th><th>${__("Outcome")}</th><th>${__("Action")}</th></tr></thead><tbody>${rows}</tbody></table></div>`);
	}
	function updateOutcome(button) {
		const d = new frappe.ui.Dialog({ title: __("Record agenda outcome"), fields: [
			{ fieldname: "outcome", fieldtype: "Select", label: __("Outcome"), options: "Done\nDeferred\nFollow-up Required", reqd: 1 },
			{ fieldname: "note", fieldtype: "Small Text", label: __("Outcome note") }], primary_action_label: __("Save outcome"),
			primary_action(values) { frappe.call({ method: "mcx_helpdesk.api.sales_workspace.update_agenda_outcome",
				args: { agenda: button.dataset.agenda, item: button.dataset.item, outcome: values.outcome, note: values.note || "" }, freeze: true,
				callback: () => { d.hide(); loadAgenda(body.find(".mcx-agenda-date").val()); } }); } });
		d.show();
	}
	function loadMembers() {
		frappe.call({ type: "GET", method: "mcx_helpdesk.api.sales_workspace.list_my_members", callback: (r) => {
			const members = r.message || [];
			const html = members.length ? `<ul class="list-unstyled">${members.map((m) => `<li><button class="btn btn-link mcx-member-link" data-name="${esc(m.name)}">${esc(m.customer_name)}</button></li>`).join("")}</ul>` : `<p class="text-muted">${__("No members are assigned to you yet.")}</p>`;
			body.find(".mcx-members-content").html(html);
		}, error: () => body.find(".mcx-members-content").text(__("Member list could not be loaded.")) });
	}
	function convertLead() {
		const d = new frappe.ui.Dialog({ title: __("Convert CRM Lead to Member"), fields: [
			{ fieldname: "lead", fieldtype: "Link", options: "CRM Lead", label: __("CRM Lead"), reqd: 1 }], primary_action_label: __("Convert"),
			primary_action(values) { frappe.call({ method: "mcx_helpdesk.api.sales_workspace.convert_lead_to_member", args: { lead: values.lead }, freeze: true,
				callback: (r) => {
					if (!r.message) return;
					d.hide();
					frappe.show_alert({ message: __("Member linked to CRM Lead"), indicator: "blue" });
					loadMembers();
					loadMemberTickets(r.message.customer);
				},
			}); } });
		d.show();
	}
	function loadMemberTickets(member) {
		const panel = body.find(".mcx-member-tickets");
		panel.text(__("Loading member tickets…"));
		frappe.call({ type: "GET", method: "mcx_helpdesk.api.sales_workspace.get_member_tickets", args: { customer: member }, callback: (r) => {
			if (!r.message) return;
			const tickets = r.message.tickets || [];
			const html = tickets.length ? `<h3>${__("Recent support tickets")}</h3><div class="table-responsive"><table class="table"><thead><tr><th>${__("Ticket")}</th><th>${__("Status")}</th><th>${__("Priority")}</th><th>${__("Action")}</th></tr></thead><tbody>${tickets.map((ticket) => `<tr><td>${esc(ticket.subject)}</td><td>${esc(ticket.status)}</td><td>${esc(ticket.priority)}</td><td><button class="btn btn-default mcx-action mcx-ticket-note" data-ticket="${esc(ticket.name)}" data-subject="${esc(ticket.subject)}">${__("Internal notes")}</button></td></tr>`).join("")}</tbody></table></div>${r.message.truncated ? `<p class="text-muted">${__("Showing the most recent 50 tickets.")}</p>` : ""}` : `<p class="text-muted">${__("No support tickets for this member.")}</p>`;
			panel.html(html);
		}, error: () => panel.text(__("Tickets could not be loaded for this member.")) });
	}
	function openTicketNotes(ticket, subject) {
		frappe.call({ type: "GET", method: "mcx_helpdesk.api.sales_notes.get_note_dialog", args: { ticket }, callback: (r) => {
			const notes = r.message.notes;
			const history = notes.length
				? `<ul>${notes.map((note) => `<li><p>${esc(note.content)}</p><small class="text-muted">${esc(frappe.datetime.str_to_user(note.creation))} · ${esc(note.sales_owner)}</small></li>`).join("")}</ul>`
				: `<p class="text-muted">${__("No internal sales notes yet.")}</p>`;
			const title = __("Internal notes: {0}", [esc(subject)]);
			if (!r.message.can_add) {
				frappe.msgprint({ title, message: history + `<p class="text-muted">${__("These notes are read-only.")}</p>` });
				return;
			}
			const d = new frappe.ui.Dialog({ title, fields: [
				{ fieldname: "history", fieldtype: "HTML", options: history },
				{ fieldname: "content", fieldtype: "Small Text", label: __("Add internal note"), description: __("Visible to authorized sales owners and support agents."), reqd: 1 },
			], primary_action_label: __("Add note"), primary_action(values) {
				frappe.call({ method: "mcx_helpdesk.api.sales_workspace.add_ticket_note", args: { ticket, content: values.content }, freeze: true,
					callback: () => { d.hide(); openTicketNotes(ticket, subject); } });
			} });
			d.show();
		}, error: () => frappe.msgprint(__("Internal notes could not be loaded for this ticket.")) });
	}
	function isSupervisor() { return frappe.user.has_role(["Sales Manager", "Agent Manager", "System Manager"]); }
	function loadTeam(date) {
		if (!isSupervisor()) return;
		frappe.call({ type: "GET", method: "mcx_helpdesk.api.sales_workspace.get_team_agenda_summary", args: { agenda_date: date }, callback: (r) => {
			const rows = r.message || [];
			const html = rows.length ? `<div class="table-responsive"><table class="table table-bordered"><thead><tr><th>${__("Sales owner")}</th><th>${__("Total")}</th><th>${__("Done")}</th><th>${__("Deferred")}</th><th>${__("Follow-up")}</th><th>${__("Pending")}</th></tr></thead><tbody>${rows.map((x) => `<tr><td>${esc(x.sales_owner)}</td><td>${x.total || 0}</td><td>${x.done || 0}</td><td>${x.deferred || 0}</td><td>${x.follow_up_required || 0}</td><td>${x.pending || 0}</td></tr>`).join("")}</tbody></table></div>` : `<p class="text-muted">${__("No team agenda has been recorded for this date.")}</p>`;
			body.find(".mcx-team-content").html(html);
		} });
	}
	function esc(value) { return frappe.utils.escape_html(String(value || "")); }
};
