# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Reasoned ticket actions and optional immutable approval records."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign_to
from frappe.desk.form.assign_to import clear as clear_assignments
from frappe.desk.form.assign_to import is_endpoint_call
from frappe.utils import escape_html, now_datetime
from helpdesk.utils import is_agent, is_agent_manager

MAX_REASON_LENGTH = 1000
FINAL_DECISIONS = {"Approved", "Rejected"}


def validate_ticket_status_change(doc, _method=None):
	"""Require a reason and prevent direct edits from bypassing configured approvals."""
	previous = doc.get_doc_before_save()
	if not previous or not doc.has_value_changed("status"):
		return

	action = _action_for_status(doc.status)
	if not action:
		return

	# Studio's requester confirmation and feedback submit the native Closed status.
	user = frappe.session.user
	if (
		doc.status == "Closed"
		and user != "Guest"
		and user == previous.raised_by
		and not previous.get("parent_ticket")
		and not (is_agent(user) or is_agent_manager(user))
	):
		return

	reason = _clean_reason(doc.flags.get("mcx_status_reason") or doc.get("mcx_status_reason"))
	if not reason:
		frappe.throw(_("Use the MCX lifecycle action to provide a reason."))
	doc.mcx_status_reason = reason

	if _approval_required(action) and not doc.flags.get("mcx_approved_status_change"):
		frappe.throw(_("This {0} action requires approval. Submit an approval request first.").format(action.lower()))


def request_ticket_action(
	ticket_name: str,
	action: str,
	reason: str,
	target_status: str | None = None,
	target_user: str | None = None,
) -> dict:
	"""Request or apply a reasoned close, revoke, or reassignment."""
	_ensure_agent()
	action = action.lower()
	cleaned_reason = _clean_reason(reason)
	ticket = frappe.get_doc("HD Ticket", ticket_name, for_update=True)
	ticket.check_permission("write")
	_action_target(action, ticket, target_status, target_user)

	if _approval_required(action):
		pending = frappe.get_all(
			"MCX Ticket Approval",
			filters={"ticket": ticket.name, "action": action.title(), "status": "Pending"},
			fields=["name", "target_status", "target_user", "reason", "requested_by"],
			limit=1,
		)
		if pending:
			request = pending[0]
			if (
				request.target_status == target_status
				and request.target_user == target_user
				and request.reason == cleaned_reason
				and request.requested_by == frappe.session.user
			):
				return {"approval": request.name, "status": "Pending", "created": False}
			frappe.throw(_("A pending {0} approval already exists for this ticket.").format(action.lower()))

		request = frappe.get_doc(
			{
				"doctype": "MCX Ticket Approval",
				"ticket": ticket.name,
				"action": action.title(),
				"target_status": target_status,
				"target_user": target_user,
				"source_status": ticket.status,
				"reason": cleaned_reason,
				"requested_by": frappe.session.user,
				"requested_on": now_datetime(),
				"status": "Pending",
			}
		)
		request.flags.mcx_approval_api = True
		request.insert(ignore_permissions=True)
		return {"approval": request.name, "status": request.status, "created": True}

	_apply_action(ticket, action, cleaned_reason, target_status, target_user)
	return {"ticket": ticket.name, "status": ticket.status, "applied": True}


def decide_ticket_action(approval_name: str, decision: str, decision_reason: str = "") -> dict:
	"""Approve or reject a pending request as a different configured approver."""
	settings = _lifecycle_settings()
	approver_role = settings.approver_role or "Agent Manager"
	roles = set(frappe.get_roles())
	if approver_role not in roles and "System Manager" not in roles:
		frappe.throw(_("You do not have the configured lifecycle approver role."), frappe.PermissionError)
	if decision not in FINAL_DECISIONS:
		frappe.throw(_("Choose Approved or Rejected."))
	if decision == "Rejected":
		cleaned_decision_reason = _clean_reason(decision_reason)
	else:
		cleaned_decision_reason = decision_reason.strip()[:MAX_REASON_LENGTH] if decision_reason else ""

	approval = frappe.get_doc("MCX Ticket Approval", approval_name, for_update=True)
	if approval.status != "Pending":
		frappe.throw(_("Only pending approval requests can be decided."))
	if approval.requested_by == frappe.session.user:
		frappe.throw(_("The requester cannot approve their own action."), frappe.PermissionError)
	ticket = frappe.get_doc("HD Ticket", approval.ticket, for_update=True)
	ticket.check_permission("write")
	approval.flags.mcx_approval_api = True
	approval.decided_by = frappe.session.user
	approval.decided_on = now_datetime()
	approval.decision_reason = cleaned_decision_reason
	if ticket.status != approval.source_status:
		approval.status = "Stale"
		approval.save(ignore_permissions=True)
		return {"approval": approval.name, "status": "Stale", "ticket": ticket.name}

	approval.status = decision
	approval.save(ignore_permissions=True)
	if decision == "Rejected":
		ticket.add_comment(
			"Info",
			_("{0} request rejected: {1}").format(approval.action, escape_html(cleaned_decision_reason)),
		)
		return {"approval": approval.name, "status": approval.status, "ticket": ticket.name}

	_apply_action(ticket, approval.action.lower(), approval.reason, approval.target_status, approval.target_user)
	return {"approval": approval.name, "status": approval.status, "ticket": ticket.name}


def reassign_ticket(ticket_name: str, target_user: str, reason: str) -> dict:
	"""Compatibility helper for a reasoned reassignment request."""
	return request_ticket_action(ticket_name, "reassign", reason, target_user=target_user)


def approval_has_permission(doc, ptype=None, user=None, **_kwargs):
	"""Expose requests to their requester and lifecycle approvers only."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	settings = _lifecycle_settings()
	approver_role = settings.approver_role or "Agent Manager"
	if not doc:
		return bool(roles.intersection({"Agent", approver_role, "System Manager"}))
	if ptype not in {"read", "select", "report", "export"}:
		return False
	if "System Manager" in roles or approver_role in roles:
		return True
	return user == doc.requested_by and ptype == "read"


def approval_query_conditions(user=None):
	"""Limit agent lists to their own requests; approvers can review the full queue."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	settings = _lifecycle_settings()
	approver_role = settings.approver_role or "Agent Manager"
	if roles.intersection({"System Manager", approver_role}):
		return None
	if "Agent" not in roles:
		return "1=0"
	return f"`tabMCX Ticket Approval`.`requested_by` = {frappe.db.escape(user)}"


def _action_target(action: str, ticket, target_status: str | None, target_user: str | None):
	if action not in {"close", "revoke", "reassign"}:
		frappe.throw(_("Choose Close, Revoke, or Reassign."))
	if action == "reassign":
		if (
			not target_user
			or not frappe.db.exists("User", {"name": target_user, "enabled": 1})
			or not frappe.db.exists("HD Agent", {"user": target_user, "is_active": 1})
		):
			frappe.throw(_("Choose an active Helpdesk agent for reassignment."))
		return
	if not target_status or not frappe.db.exists("HD Ticket Status", target_status):
		frappe.throw(_("Choose a valid Helpdesk ticket status."))
	category = frappe.db.get_value("HD Ticket Status", target_status, "category")
	if action == "revoke" and target_status != "Revoked":
		frappe.throw(_("Choose the configured Revoked status."))
	if action == "close" and (target_status == "Revoked" or category not in {"Resolved", "Closed"}):
		frappe.throw(_("Choose a Resolved or Closed status."))
	if ticket.status_category == "Closed" or (action == "close" and ticket.status_category == "Resolved" and category != "Closed"):
		frappe.throw(_("This ticket is already closed or resolved."))


def _apply_action(ticket, action: str, reason: str, target_status: str | None, target_user: str | None):
	if action == "reassign":
		previous = frappe.flags.get("mcx_lifecycle_reassignment")
		frappe.flags.mcx_lifecycle_reassignment = {
			"ticket": ticket.name,
			"target_user": target_user,
		}
		try:
			clear_assignments("HD Ticket", ticket.name)
			assign_to({"assign_to": [target_user], "doctype": "HD Ticket", "name": ticket.name})
		finally:
			frappe.flags.mcx_lifecycle_reassignment = previous
		message = _("Reassigned to {0}: {1}").format(target_user, escape_html(reason))
		ticket.add_comment("Info", message)
		return

	ticket.status = target_status
	ticket.mcx_status_reason = reason
	ticket.flags.mcx_status_reason = reason
	ticket.flags.mcx_approved_status_change = True
	ticket.save()
	ticket.add_comment("Info", _("{0}: {1}").format(action.title(), escape_html(reason)))


def _approval_required(action: str) -> bool:
	settings = _lifecycle_settings()
	field = {
		"close": "require_close_approval",
		"revoke": "require_revoke_approval",
		"reassign": "require_reassignment_approval",
	}.get(action)
	return bool(field and settings.get(field))


def _lifecycle_settings():
	if not frappe.db.exists("DocType", "MCX Lifecycle Settings"):
		return frappe._dict()
	return frappe.get_cached_doc("MCX Lifecycle Settings")


def _action_for_status(status: str) -> str | None:
	if status == "Revoked":
		return "revoke"
	category = frappe.db.get_value("HD Ticket Status", status, "category")
	if category in {"Resolved", "Closed"}:
		return "close"
	return None


def _clean_reason(reason: str | None) -> str:
	cleaned = reason.strip() if isinstance(reason, str) else ""
	if not cleaned or len(cleaned) > MAX_REASON_LENGTH:
		frappe.throw(_("Enter a reason of up to 1,000 characters."))
	return cleaned


def _ensure_agent():
	if not (is_agent() or is_agent_manager()):
		frappe.throw(_("Only Helpdesk agents may request ticket lifecycle actions."), frappe.PermissionError)


def validate_native_ticket_assignment(doc, _method=None):
	"""Prevent the native assignment dialog from bypassing configured approval."""
	if doc.reference_type != "HD Ticket" or not _approval_required("reassign"):
		return
	context = frappe.flags.get("mcx_lifecycle_reassignment") or {}
	if context.get("ticket") == doc.reference_name and context.get("target_user") == doc.allocated_to:
		return
	if getattr(frappe.flags, "mcx_escalating", False):
		return
	# Frappe Assignment Rules create a new ToDo with this field set. Permit that
	# server-managed routing path while requiring approvals for user-driven edits.
	if doc.is_new() and doc.assignment_rule:
		return
	previous = doc.get_doc_before_save()
	if previous:
		changed = doc.has_value_changed("allocated_to") or doc.has_value_changed("status")
		if not changed:
			return
		# Helpdesk clears out-of-team assignments while saving a routing change.
		# Keep that native invariant, while blocking user-facing assign/remove RPCs.
		if doc.status in {"Cancelled", "Closed"} and not any(
			is_endpoint_call(method)
			for method in (
				"frappe.desk.form.assign_to.add",
				"frappe.desk.form.assign_to.remove",
				"frappe.desk.form.assign_to.remove_multiple",
				"frappe.desk.form.assign_to.close_all_assignments",
			)
		):
			return
	elif not frappe.db.exists(
		"ToDo",
		{"reference_type": "HD Ticket", "reference_name": doc.reference_name, "status": "Open"},
	):
		# First assignment of a newly created or currently unassigned ticket is routing.
		return
	frappe.throw(
		_("This ticket requires an approved reassignment request with a reason."),
		frappe.PermissionError,
	)


def validate_native_ticket_unassignment(doc, _method=None):
	"""Require the approved action context before clearing existing assignments."""
	if doc.reference_type != "HD Ticket" or not _approval_required("reassign"):
		return
	context = frappe.flags.get("mcx_lifecycle_reassignment") or {}
	if context.get("ticket") == doc.reference_name or getattr(frappe.flags, "mcx_escalating", False):
		return
	frappe.throw(
		_("This ticket requires an approved reassignment request with a reason."),
		frappe.PermissionError,
	)
