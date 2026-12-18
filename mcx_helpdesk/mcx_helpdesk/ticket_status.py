# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import escape_html
from helpdesk.utils import is_agent, is_agent_manager


class NativeInboundReplyContext:
	def on_communication_update(self, communication):
		previous = self.flags.mcx_inbound_reply
		self.flags.mcx_inbound_reply = bool(
			communication.flags.in_receive and communication.sent_or_received == "Received"
		)
		try:
			return super().on_communication_update(communication)
		finally:
			self.flags.mcx_inbound_reply = previous


def validate_reopen_reason(doc, _method=None):
	"""Keep automatic reply reopens and require a reason for manual changes."""
	previous = doc.get_doc_before_save()
	if not previous or previous.status_category != "Resolved" or doc.status_category == "Resolved":
		return

	member_reply = doc.flags.customer_reply_reopen and not is_agent()
	inbound_reply = doc.flags.mcx_inbound_reply and doc.has_value_changed("last_customer_response")
	if doc.status_category == "Open" and (member_reply or inbound_reply):
		return
	if not doc.flags.mcx_reopen_reason:
		frappe.throw(_("Use the Reopen action to provide a reason."))


def reopen_ticket(ticket_name: str, status: str, reason: str) -> dict:
	cleaned_reason = reason.strip()
	if not cleaned_reason or len(cleaned_reason) > 1000:
		frappe.throw(_("Enter a reason of up to 1,000 characters to reopen this ticket."))

	ticket = frappe.get_doc("HD Ticket", ticket_name, for_update=True)
	ticket.check_permission("write")
	if ticket.status_category != "Resolved":
		frappe.throw(_("Only resolved or closed tickets can be reopened."))
	if frappe.conf.get("mcx_helpdesk_reopen_requires_supervisor") is True and not is_agent_manager():
		frappe.throw(_("An active Helpdesk agent manager must reopen this ticket."), frappe.PermissionError)

	reopen_status = ticket.ticket_reopen_status
	if status not in {reopen_status, "Revoked"}:
		frappe.throw(_("Choose the configured Helpdesk reopen status."))
	if frappe.db.get_value("HD Ticket Status", reopen_status, "category") != "Open":
		frappe.throw(_("The configured reopen status must belong to the Open category."))

	ticket.status = reopen_status
	ticket.flags.mcx_reopen_reason = cleaned_reason
	ticket.save()
	ticket.add_comment("Info", _("Reopened: {0}").format(escape_html(cleaned_reason)))
	return {"name": ticket.name, "status": ticket.status}
