# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""CRM Organization link: form script and demo organizations. No-op without CRM."""

from __future__ import annotations

import frappe

from mcx_helpdesk.mcx_helpdesk.crm_link import crm_installed

FORM_SCRIPT_NAME = "MCX Organization Tickets"

ORGANIZATION_TICKETS_SCRIPT = """
async function setupForm({ doc, call, $dialog, toast }) {
	function escapeHtml(value) {
		return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
			"&": "&amp;",
			"<": "&lt;",
			">": "&gt;",
			'"': "&quot;",
			"'": "&#39;",
		})[ch]);
	}
	return {
		actions: [
			{
				label: __("Tickets"),
				onClick: async () => {
					try {
						const result = await call(
							"mcx_helpdesk.api.crm.get_organization_tickets",
							{ organization: doc.name }
						);
						const tickets = result.tickets || [];
						const customer = result.customer;
						let html = "";
						if (customer) {
							html += "<p>" + __("Member: {0}", [escapeHtml(customer)]) + "</p>";
						} else {
							html += "<p>" + __("No Helpdesk member is linked to this organization.") + "</p>";
						}
						if (tickets.length) {
							html += "<ul class=\\"mt-2 space-y-1\\">";
							for (const ticket of tickets) {
								const label =
									escapeHtml(ticket.name) +
									" — " +
									escapeHtml(ticket.subject) +
									" (" +
									escapeHtml(ticket.status) +
									")";
								if (result.can_open) {
									html +=
										"<li><a class=\\"text-ink-gray-9 underline\\" href=\\"/helpdesk/tickets/" +
										encodeURIComponent(ticket.name) +
										"\\">" +
										label +
										"</a></li>";
								} else {
									html += "<li>" + label + "</li>";
								}
							}
							html += "</ul>";
						} else if (customer) {
							html += "<p>" + __("No open tickets.") + "</p>";
						}
						if (result.truncated) {
							html += "<p>" + __("Showing the 50 most recently updated tickets.") + "</p>";
						}
						$dialog({
							title: __("Open tickets"),
							html,
						});
					} catch (e) {
						toast.error(
							(e && e.messages && e.messages[0]) ||
								(e && e.message) ||
								__("Could not load tickets")
						);
					}
				},
			},
		],
	};
}
"""


def ensure_crm_organization_tickets_script():
	if not crm_installed() or not frappe.db.exists("DocType", "CRM Form Script"):
		return
	if frappe.db.exists("CRM Form Script", FORM_SCRIPT_NAME):
		frappe.db.set_value(
			"CRM Form Script",
			FORM_SCRIPT_NAME,
			{"script": ORGANIZATION_TICKETS_SCRIPT.strip(), "enabled": 1, "dt": "CRM Organization"},
		)
		return
	frappe.get_doc(
		{
			"doctype": "CRM Form Script",
			"name": FORM_SCRIPT_NAME,
			"dt": "CRM Organization",
			"view": "Form",
			"enabled": 1,
			"is_standard": 0,
			"script": ORGANIZATION_TICKETS_SCRIPT.strip(),
		}
	).insert(ignore_permissions=True)


def ensure_demo_crm_organizations():
	"""Create matching CRM Organizations for seeded HD Customers (demo only)."""
	if not crm_installed():
		return
	from mcx_helpdesk.setup.demo import is_demo_mode_enabled
	from mcx_helpdesk.setup.seed_data import CUSTOMERS

	if not is_demo_mode_enabled():
		return
	if not frappe.db.has_column("HD Customer", "crm_organization"):
		return

	for row in CUSTOMERS:
		name = row["customer_name"]
		if not frappe.db.exists("CRM Organization", name):
			frappe.get_doc(
				{
					"doctype": "CRM Organization",
					"organization_name": name,
					"website": "https://" + row["domain"],
				}
			).insert(ignore_permissions=True)
		if not frappe.db.exists("HD Customer", name):
			continue
		current = frappe.db.get_value("HD Customer", name, "crm_organization")
		if current:
			continue
		taken = frappe.db.get_value(
			"HD Customer",
			{"crm_organization": name, "name": ["!=", name]},
			"name",
		)
		if taken:
			continue
		customer = frappe.get_doc("HD Customer", name)
		customer.crm_organization = name
		customer.save(ignore_permissions=True)
