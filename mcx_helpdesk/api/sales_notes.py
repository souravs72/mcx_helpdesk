"""Read-only note history and allowed actions for the selected member ticket."""

import frappe

from mcx_helpdesk.mcx_helpdesk.sales_workspace import list_ticket_notes, require_sales_owner_ticket


@frappe.whitelist(methods=["GET"])
def get_note_dialog(ticket: str) -> dict:
	owned = require_sales_owner_ticket(ticket)
	return {
		"notes": list_ticket_notes(ticket),
		"can_add": owned.status_category != "Resolved"
		and frappe.has_permission("MCX Sales Ticket Note", "create"),
	}
