# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Parent/child HD Ticket links. Children are agent-only; closing the parent closes them."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime
from helpdesk.utils import is_admin, is_agent

_helpdesk_permission_query_parenthesized = False
_helpdesk_customers_to_notify_wrapped = False

CHILD_LIST_FIELDS = (
	"name",
	"subject",
	"status",
	"status_category",
	"agent_group",
	"priority",
	"modified",
	"creation",
)


def validate_parent_ticket(doc, method=None):
	"""Reject cycles, grandchildren, and portal-set parent links."""
	if doc.doctype != "HD Ticket":
		return
	if not _has_parent_ticket_column():
		return

	parent = doc.get("parent_ticket") or ""
	if parent and not isinstance(parent, str):
		frappe.throw(_("Parent Ticket must be a ticket name."), frappe.ValidationError)

	if not doc.is_new() and doc.has_value_changed("parent_ticket"):
		previous = doc.get_doc_before_save()
		old = (previous.get("parent_ticket") if previous else None) or ""
		if old:
			frappe.throw(_("Cannot unlink or reparent a child ticket."), frappe.ValidationError)
		if not is_agent():
			frappe.throw(_("Only agents can change Parent Ticket."), frappe.PermissionError)

	if not parent:
		return

	if not is_agent():
		frappe.throw(_("Only agents can create child tickets."), frappe.PermissionError)
	if doc.name and parent == doc.name:
		frappe.throw(_("A ticket cannot be its own parent."), frappe.ValidationError)
	if not frappe.db.exists("HD Ticket", parent):
		frappe.throw(_("Parent Ticket {0} does not exist.").format(parent), frappe.DoesNotExistError)
	parent_doc = frappe.get_doc("HD Ticket", parent)
	frappe.has_permission("HD Ticket", doc=parent_doc, ptype="read", throw=True)
	if parent_doc.get("parent_ticket"):
		frappe.throw(_("Child tickets cannot have children."), frappe.ValidationError)
	if doc.name and frappe.db.exists("HD Ticket", {"parent_ticket": doc.name}):
		frappe.throw(_("A ticket that has children cannot become a child."), frappe.ValidationError)
	if parent_doc.status_category == "Resolved":
		frappe.throw(_("Cannot add a child ticket to a closed parent."), frappe.ValidationError)


def on_ticket_update(doc, method=None):
	if doc.doctype != "HD Ticket" or not _has_parent_ticket_column():
		return
	if getattr(frappe.flags, "mcx_child_ticket_hook", False):
		return
	if not _status_moved_to_resolved(doc):
		return

	if doc.get("parent_ticket"):
		_comment_parent_if_children_complete(doc)
		return
	_cascade_close_children(doc)


def create_child_ticket(
	parent_ticket: str,
	subject: str,
	description: str | None = None,
	agent_group: str | None = None,
) -> dict:
	"""Insert a child HD Ticket copied from the parent. Agent-only callers."""
	_require_str("parent_ticket", parent_ticket)
	_require_str("subject", subject)
	if description is not None and not isinstance(description, str):
		frappe.throw(_("description must be a string."), frappe.ValidationError)
	if agent_group is not None and not isinstance(agent_group, str):
		frappe.throw(_("agent_group must be a string."), frappe.ValidationError)

	frappe.has_permission("HD Ticket", doc=parent_ticket, ptype="read", throw=True)
	parent = frappe.get_doc("HD Ticket", parent_ticket)
	if parent.get("parent_ticket"):
		frappe.throw(_("Child tickets cannot have children."), frappe.ValidationError)
	if parent.status_category == "Resolved":
		frappe.throw(_("Cannot add a child ticket to a closed parent."), frappe.ValidationError)

	child = frappe.get_doc(
		{
			"doctype": "HD Ticket",
			"subject": subject.strip(),
			"description": (description or "").strip() or parent.description or subject.strip(),
			"parent_ticket": parent.name,
			"contact": parent.contact,
			"customer": parent.customer,
			"priority": parent.priority,
			"ticket_type": parent.ticket_type,
			"sub_issue_type": parent.get("sub_issue_type"),
			"agent_group": (agent_group or "").strip() or parent.agent_group,
			"via_customer_portal": 0,
		}
	)

	previous_sync = getattr(frappe.flags, "initial_sync", False)
	frappe.flags.initial_sync = True
	try:
		child.insert()
	finally:
		frappe.flags.initial_sync = previous_sync

	return {"name": child.name, "subject": child.subject, "status": child.status}


def get_children(parent_ticket: str) -> list[dict]:
	_require_str("parent_ticket", parent_ticket)
	frappe.has_permission("HD Ticket", doc=parent_ticket, ptype="read", throw=True)
	if not _has_parent_ticket_column():
		return []
	return frappe.get_all(
		"HD Ticket",
		filters={"parent_ticket": parent_ticket},
		fields=list(CHILD_LIST_FIELDS),
		order_by="creation asc",
	)


def has_permission(doc, ptype=None, user=None, debug=False):
	"""Deny non-agents any child ticket. Return True so Helpdesk's hook still runs."""
	user = user or frappe.session.user
	if not doc.get("parent_ticket"):
		return True
	if is_admin(user) or is_agent(user):
		return True
	return False


def permission_query(user: str | None = None, doctype: str | None = None) -> str | None:
	"""Hide child tickets from portal lists. Combined with Helpdesk's clause via AND."""
	ensure_helpdesk_child_ticket_hooks()
	user = user or frappe.session.user
	if is_admin(user) or is_agent(user):
		return None
	if not _has_parent_ticket_column():
		return None
	return "(ifnull(`tabHD Ticket`.parent_ticket, '') = '')"


def ensure_helpdesk_child_ticket_hooks() -> None:
	ensure_helpdesk_permission_query_parenthesized()
	ensure_helpdesk_customers_to_notify_skips_children()


def ensure_helpdesk_permission_query_parenthesized() -> None:
	"""Helpdesk's customer clause uses OR. Frappe AND-joins hook SQL without wrapping
	each result, so `A OR B AND C` only applies C to B. Wrap Helpdesk's function so
	the child-ticket filter applies to the whole clause.
	"""
	global _helpdesk_permission_query_parenthesized
	if _helpdesk_permission_query_parenthesized:
		return
	try:
		from helpdesk.helpdesk.doctype.hd_ticket.hd_ticket import permission_query as hd_query
		import helpdesk.helpdesk.doctype.hd_ticket.hd_ticket as hd_ticket_mod
	except ImportError:
		return

	if getattr(hd_query, "_mcx_parenthesized", False):
		_helpdesk_permission_query_parenthesized = True
		return

	def wrapped(user: str | None = None, doctype: str | None = None):
		cond = hd_query(user)
		if cond:
			return f"({cond})"
		return cond

	wrapped._mcx_parenthesized = True
	hd_ticket_mod.permission_query = wrapped
	_helpdesk_permission_query_parenthesized = True


def ensure_helpdesk_customers_to_notify_skips_children() -> None:
	"""Child tickets copy customer. Helpdesk pings that customer's managers on insert."""
	global _helpdesk_customers_to_notify_wrapped
	if _helpdesk_customers_to_notify_wrapped:
		return
	try:
		import helpdesk.helpdesk.doctype.hd_ticket.hd_ticket as hd_ticket_mod
	except ImportError:
		return

	original = hd_ticket_mod.get_customers_to_notify
	if getattr(original, "_mcx_skip_children", False):
		_helpdesk_customers_to_notify_wrapped = True
		return

	def wrapped(ticket):
		if getattr(ticket, "parent_ticket", None):
			return set()
		return original(ticket)

	wrapped._mcx_skip_children = True
	hd_ticket_mod.get_customers_to_notify = wrapped
	_helpdesk_customers_to_notify_wrapped = True


def _cascade_close_children(parent) -> None:
	open_children = frappe.get_all(
		"HD Ticket",
		filters={
			"parent_ticket": parent.name,
			"status_category": ["!=", "Resolved"],
		},
		fields=["name", "first_responded_on", "response_by", "resolution_by"],
	)
	if not open_children:
		return

	closed_status = _closed_status()
	now = now_datetime()
	has_agreement = frappe.db.has_column("HD Ticket", "agreement_status")
	has_risk_level = frappe.db.has_column("HD Ticket", "mcx_sla_risk_level")
	has_risk_pct = frappe.db.has_column("HD Ticket", "mcx_sla_risk_pct")
	has_risk_target = frappe.db.has_column("HD Ticket", "mcx_sla_risk_target")
	has_risk_notified = frappe.db.has_column("HD Ticket", "mcx_sla_risk_notified_level")
	# set_value skips HD Ticket.save(), so customers are not mailed feedback.
	for row in open_children:
		first = row.first_responded_on or now
		failed = bool(
			row.response_by and get_datetime(row.response_by) < get_datetime(first)
		) or bool(
			row.resolution_by and get_datetime(row.resolution_by) < get_datetime(now)
		)
		values = {
			"status": closed_status,
			"status_category": "Resolved",
			"resolution_date": now,
			"first_responded_on": first,
		}
		if has_agreement:
			values["agreement_status"] = "Failed" if failed else "Fulfilled"
		if has_risk_level:
			values["mcx_sla_risk_level"] = "None"
		if has_risk_pct:
			values["mcx_sla_risk_pct"] = 0
		if has_risk_target:
			values["mcx_sla_risk_target"] = ""
		if has_risk_notified:
			values["mcx_sla_risk_notified_level"] = "None"
		frappe.db.set_value(
			"HD Ticket",
			row.name,
			values,
			update_modified=True,
		)


def _comment_parent_if_children_complete(child) -> None:
	parent_name = child.parent_ticket
	parent_category = frappe.db.get_value("HD Ticket", parent_name, "status_category")
	if parent_category == "Resolved":
		return
	still_open = frappe.db.exists(
		"HD Ticket",
		{
			"parent_ticket": parent_name,
			"status_category": ["!=", "Resolved"],
			"name": ["!=", child.name],
		},
	)
	if still_open:
		return

	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Comment",
			"reference_doctype": "HD Ticket",
			"reference_name": parent_name,
			"content": _("All child tickets of {0} are closed.").format(parent_name),
		}
	).insert(ignore_permissions=True)


def _status_moved_to_resolved(doc) -> bool:
	return doc.status_category == "Resolved" and bool(doc.has_value_changed("status_category"))


def _closed_status() -> str:
	if frappe.db.exists("HD Ticket Status", "Closed"):
		return "Closed"
	status = frappe.db.get_value("HD Ticket Status", {"category": "Resolved"}, "name")
	if not status:
		frappe.throw(_("No Resolved ticket status is configured."), frappe.ValidationError)
	return status


def _require_str(field: str, value) -> None:
	if not isinstance(value, str) or not value.strip():
		frappe.throw(
			_("{0} must be a non-empty string.").format(field),
			frappe.ValidationError,
		)


def _has_parent_ticket_column() -> bool:
	return bool(frappe.db.has_column("HD Ticket", "parent_ticket"))
