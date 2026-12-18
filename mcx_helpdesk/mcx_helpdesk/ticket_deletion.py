"""Single permission rule for Helpdesk and normal Frappe ticket deletion."""

import frappe
from frappe import _

SETTINGS = "MCX Ticket Deletion Settings"


def can_delete_ticket(ticket) -> bool:
	if frappe.session.user == "Administrator":
		return True
	if frappe.session.user == "Guest" or frappe.get_cached_value("User", frappe.session.user, "user_type") != "System User":
		return False
	if not frappe.db.exists("DocType", SETTINGS):
		return False
	settings = frappe.get_cached_doc(SETTINGS)
	allowed = {row.role for row in settings.allowed_roles}
	return bool(allowed.intersection(frappe.get_roles()) and frappe.has_permission("HD Ticket", "read", doc=ticket))


def require_ticket_delete_permission(doc, method=None) -> None:
	if not can_delete_ticket(doc):
		frappe.throw(_("Your roles are not allowed to delete this ticket."), frappe.PermissionError)
