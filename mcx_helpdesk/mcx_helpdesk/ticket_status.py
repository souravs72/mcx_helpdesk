# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Revoke and reopen HD Tickets with a required reason. No approval chain."""

from __future__ import annotations

import frappe
from frappe import _
from helpdesk.utils import is_agent

REVOKED_STATUS = "Revoked"


def validate_status_reason(doc, method=None):
	"""Require a reason when revoking or reopening, except inbound-email reopens."""
	if doc.doctype != "HD Ticket" or doc.is_new():
		return
	if not doc.has_value_changed("status"):
		return

	reason = _fresh_reason(doc)
	if _is_revoke(doc.status):
		if not is_agent():
			frappe.throw(_("Only agents can revoke a ticket."), frappe.PermissionError)
		_require_reason(reason)
		doc.flags.mcx_status_comment = ("Revoked", reason)
		return
	if _is_reopen(doc):
		if _is_system_reopen(doc):
			return
		_require_reason(reason)
		doc.flags.mcx_status_comment = ("Reopened", reason)


def comment_status_reason(doc, method=None):
	"""Write the internal comment after a revoke or reopen save, including set_value."""
	payload = getattr(doc.flags, "mcx_status_comment", None)
	if not payload:
		return
	kind, reason = payload
	if not isinstance(kind, str) or not isinstance(reason, str) or not reason.strip():
		return
	_comment_reason(doc, kind, reason.strip())


def apply_status_with_reason(ticket_name: str, status: str, reason: str) -> dict:
	"""Set status to Revoked or to the reopen status, with a stored reason and comment."""
	_require_str("ticket_name", ticket_name)
	_require_str("status", status)
	_require_reason(reason)

	frappe.has_permission("HD Ticket", doc=ticket_name, ptype="write", throw=True)
	doc = frappe.get_doc("HD Ticket", ticket_name)
	if doc.status == status:
		frappe.throw(_("Ticket is already {0}.").format(status), frappe.ValidationError)

	if _is_revoke(status):
		if not is_agent():
			frappe.throw(_("Only agents can revoke a ticket."), frappe.PermissionError)
		if not frappe.db.exists("HD Ticket Status", REVOKED_STATUS):
			frappe.throw(
				_("Ticket status {0} is not configured.").format(REVOKED_STATUS),
				frappe.ValidationError,
			)
	elif not _would_reopen(doc, status):
		frappe.throw(
			_("Only revoke and reopen accept a reason through this method."),
			frappe.ValidationError,
		)

	cleaned = reason.strip()
	frappe.flags.mcx_status_reason = cleaned
	if _has_reason_column():
		doc.mcx_status_reason = cleaned
	doc.status = status
	try:
		doc.save()
	finally:
		frappe.flags.mcx_status_reason = None
	return {"name": doc.name, "status": doc.status}


def _is_revoke(status: str) -> bool:
	return status == REVOKED_STATUS


def _is_reopen(doc) -> bool:
	previous = doc.get_doc_before_save()
	if not previous:
		return False
	return previous.status_category == "Resolved" and doc.status_category == "Open"


def _would_reopen(doc, new_status: str) -> bool:
	new_category = frappe.db.get_value("HD Ticket Status", new_status, "category")
	return doc.status_category == "Resolved" and new_category == "Open"


def _is_system_reopen(doc) -> bool:
	return bool(
		getattr(frappe.flags, "customer_reply_reopen", False)
		or getattr(doc.flags, "customer_reply_reopen", False)
		or getattr(doc.flags, "new_communication", False)
	)


def _fresh_reason(doc) -> str:
	flag = getattr(frappe.flags, "mcx_status_reason", None)
	if isinstance(flag, str) and flag.strip():
		return flag.strip()
	if _has_reason_column() and doc.has_value_changed("mcx_status_reason"):
		value = doc.get("mcx_status_reason")
		if isinstance(value, str) and value.strip():
			return value.strip()
	return ""


def _require_reason(reason: str) -> None:
	if not isinstance(reason, str) or not reason.strip():
		frappe.throw(_("A reason is required."), frappe.ValidationError)


def _require_str(field: str, value) -> None:
	if not isinstance(value, str) or not value.strip():
		frappe.throw(
			_("{0} must be a non-empty string.").format(field),
			frappe.ValidationError,
		)


def _comment_reason(doc, kind: str, reason: str) -> None:
	escaped = frappe.utils.escape_html(reason)
	if kind == "Revoked":
		content = _("Revoked: {0}").format(escaped)
	else:
		content = _("Reopened: {0}").format(escaped)
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Comment",
			"reference_doctype": "HD Ticket",
			"reference_name": doc.name,
			"content": content,
		}
	).insert(ignore_permissions=True)


def _has_reason_column() -> bool:
	return bool(frappe.db.has_column("HD Ticket", "mcx_status_reason"))
