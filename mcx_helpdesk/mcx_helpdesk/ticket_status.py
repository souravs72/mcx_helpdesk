# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import escape_html, validate_email_address
from helpdesk.utils import is_agent, is_agent_manager


def queue_requester_status_email(doc, _method=None):
	"""Queue mail for a requester-facing lifecycle transition."""
	previous = doc.get_doc_before_save()
	if (
		not previous
		or not doc.has_value_changed("status")
		or frappe.flags.initial_sync
		or doc.get("parent_ticket")
		or previous.raised_by != doc.raised_by
		or not doc.raised_by
		or validate_email_address(doc.raised_by) != doc.raised_by
		or doc.skip_email_workflow()
	):
		return

	if not (
		doc.status == "Closed"
		or (doc.status_category == "Resolved" and doc.status != "Revoked")
		or (previous.status_category in {"Resolved", "Closed"} and doc.status_category == "Open")
	):
		return

	feedback_enabled, feedback_status = frappe.get_cached_value(
		"HD Settings", "HD Settings", ["enable_email_ticket_feedback", "send_email_feedback_on_status"]
	)
	if (
		feedback_enabled
		and not doc.via_customer_portal
		and not doc.feedback_rating
		and doc.key
		and (feedback_status == doc.status or (feedback_status == "" and doc.status == "Closed"))
	):
		return

	public_status = frappe.get_cached_value("HD Ticket Status", doc.status, "label_customer") or doc.status_category
	message = _("Your support ticket #{0} is now {1}.").format(escape_html(doc.name), escape_html(public_status))
	link = '<a href="{0}">{1}</a>'.format(escape_html(doc.portal_uri), _("View ticket"))
	frappe.enqueue(
		"frappe.sendmail",
		queue="short",
		enqueue_after_commit=True,
		recipients=[doc.raised_by],
		subject=_("Status update for ticket #{0}").format(doc.name),
		message=f"<p>{message}</p><p>{link}</p>",
		reference_doctype=doc.doctype,
		reference_name=doc.name,
		email_headers={"X-Auto-Generated": "mcx-hd-status-update"},
	)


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
	if status != reopen_status:
		frappe.throw(_("Choose the configured Helpdesk reopen status."))
	if frappe.db.get_value("HD Ticket Status", reopen_status, "category") != "Open":
		frappe.throw(_("The configured reopen status must belong to the Open category."))

	ticket.status = reopen_status
	ticket.flags.mcx_reopen_reason = cleaned_reason
	ticket.save()
	ticket.add_comment("Info", _("Reopened: {0}").format(escape_html(cleaned_reason)))
	return {"name": ticket.name, "status": ticket.status}
