# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Agent-only ticket decomposition with native Helpdesk lifecycle handling."""

from __future__ import annotations

import frappe
from frappe import _
from helpdesk.utils import is_agent, is_admin


CHILD_FIELDS = (
	"name",
	"subject",
	"status",
	"status_category",
	"agent_group",
	"priority",
	"creation",
)


def validate_parent_ticket(doc, method=None):
	if doc.doctype != "HD Ticket" or not frappe.db.has_column("HD Ticket", "parent_ticket"):
		return

	parent_name = doc.get("parent_ticket")
	previous = doc.get_doc_before_save()
	old_parent = previous.get("parent_ticket") if previous else None
	if old_parent and old_parent != parent_name:
		frappe.throw(_("A child ticket cannot be unlinked or moved to another parent."))
	if parent_name:
		if not _can_manage_children():
			frappe.throw(
				_("Only Helpdesk agents can create child tickets."), frappe.PermissionError
			)
		if parent_name == doc.name:
			frappe.throw(_("A ticket cannot be its own parent."))
		parent = frappe.get_doc("HD Ticket", parent_name, for_update=True)
		parent.check_permission("read")
		if parent.get("parent_ticket"):
			frappe.throw(_("Child tickets cannot have child tickets."))
		if parent.status_category == "Resolved":
			frappe.throw(_("A resolved ticket cannot have a new child."))
		if not doc.is_new() and old_parent != parent_name:
			frappe.throw(_("An existing ticket cannot be converted into a child."))
		# Children are internal work items. Keeping these unset is part of
		# the Helpdesk customer-visibility boundary.
		doc.customer = None
		doc.contact = None
		doc.raised_by = None

	if doc.get("parent_ticket"):
		return
	if previous and previous.status_category != "Resolved" and doc.status_category == "Resolved":
		frappe.db.get_value("HD Ticket", doc.name, "name", for_update=True)
		open_children = frappe.db.exists(
			"HD Ticket",
			{"parent_ticket": doc.name, "status_category": ["!=", "Resolved"]},
		)
		if open_children:
			frappe.throw(_("Resolve all child tickets before resolving the parent."))


def validate_parent_has_no_children(doc, method=None):
	if frappe.db.has_column("HD Ticket", "parent_ticket") and not doc.get("parent_ticket"):
		frappe.db.get_value("HD Ticket", doc.name, "name", for_update=True)
		if frappe.db.exists("HD Ticket", {"parent_ticket": doc.name}):
			frappe.throw(_("A parent ticket with child tickets cannot be deleted."))


def on_ticket_update(doc, method=None):
	if (
		doc.doctype != "HD Ticket"
		or not doc.get("parent_ticket")
		or not doc.has_value_changed("status_category")
		or doc.status_category != "Resolved"
		or not _auto_resolve_parent_enabled()
	):
		return
	frappe.enqueue(
		"mcx_helpdesk.mcx_helpdesk.child_tickets.resolve_parent_if_children_complete",
		queue="short",
		enqueue_after_commit=True,
		parent_ticket=doc.parent_ticket,
	)


def create_child_ticket(
	parent_ticket: str,
	subject: str,
	description: str | None = None,
	agent_group: str | None = None,
) -> dict:
	_require_text("parent_ticket", parent_ticket, 140)
	_require_text("subject", subject, 140)
	if description is not None and not isinstance(description, str):
		frappe.throw(_("Description must be text."), frappe.ValidationError)
	if agent_group is not None and not isinstance(agent_group, str):
		frappe.throw(_("Department must be text."), frappe.ValidationError)
	if not _can_manage_children():
		frappe.throw(
			_("Only Helpdesk agents can create child tickets."), frappe.PermissionError
		)

	parent = frappe.get_doc("HD Ticket", parent_ticket, for_update=True)
	parent.check_permission("read")
	if parent.get("parent_ticket"):
		frappe.throw(_("Child tickets cannot have child tickets."))
	if parent.status_category == "Resolved":
		frappe.throw(_("A resolved ticket cannot have a new child."))

	team = (agent_group or "").strip() or parent.agent_group
	if team and not frappe.db.exists("HD Team", {"name": team, "disabled": 0}):
		frappe.throw(_("Choose an active Helpdesk department."), frappe.ValidationError)

	child = frappe.get_doc(
		{
			"doctype": "HD Ticket",
			"subject": subject.strip(),
			"description": (description or "").strip() or subject.strip(),
			"parent_ticket": parent.name,
			"agent_group": team,
			"priority": parent.priority,
			"ticket_type": parent.ticket_type,
			"via_customer_portal": 0,
		}
	).insert()
	return {"name": child.name, "subject": child.subject, "status": child.status}


def get_children(parent_ticket: str) -> list[dict]:
	_require_text("parent_ticket", parent_ticket, 140)
	if not _can_manage_children():
		frappe.throw(
			_("Only Helpdesk agents can view child tickets."), frappe.PermissionError
		)
	parent = frappe.get_doc("HD Ticket", parent_ticket)
	parent.check_permission("read")
	return frappe.get_all(
		"HD Ticket",
		filters={"parent_ticket": parent.name},
		fields=list(CHILD_FIELDS),
		order_by="creation asc",
	)


def has_permission(doc, ptype=None, user=None, debug=False):
	if doc.get("parent_ticket"):
		user = user or frappe.session.user
		return bool(is_admin(user) or is_agent(user))
	return True


def resolve_parent_if_children_complete(parent_ticket: str) -> bool:
	"""Close a parent in a committed job after rechecking all child states."""
	if not _auto_resolve_parent_enabled():
		return False
	parent = frappe.get_doc("HD Ticket", parent_ticket, for_update=True)
	if parent.get("parent_ticket") or parent.status_category == "Resolved":
		return False
	children_exist = frappe.db.exists("HD Ticket", {"parent_ticket": parent.name})
	open_children = frappe.db.exists(
		"HD Ticket",
		{"parent_ticket": parent.name, "status_category": ["!=", "Resolved"]},
	)
	if not children_exist or open_children:
		return False

	closed_status = "Closed" if frappe.db.exists("HD Ticket Status", "Closed") else None
	if not closed_status:
		closed_status = frappe.db.get_value("HD Ticket Status", {"category": "Resolved"}, "name")
	if not closed_status:
		frappe.throw(_("Configure a resolved Helpdesk status before enabling parent auto-resolution."))
	from mcx_helpdesk.mcx_helpdesk.lifecycle_approval import _approval_required

	if _approval_required("close"):
		return False
	parent.status = closed_status
	parent.flags.mcx_status_reason = _("All child tickets were resolved.")
	parent.flags.mcx_approved_status_change = True
	parent.save(ignore_permissions=True)
	parent.add_comment("Info", _("Parent ticket resolved after all child tickets were resolved."))
	return True


def _can_manage_children() -> bool:
	return bool(is_admin() or is_agent())


def _auto_resolve_parent_enabled() -> bool:
	doctype = "MCX Escalation Settings"
	fieldname = "auto_resolve_parent_when_children_resolved"
	if frappe.db.exists("DocType", doctype) and frappe.get_meta(doctype).has_field(fieldname):
		return bool(frappe.db.get_single_value(doctype, fieldname))
	return bool(frappe.conf.get("mcx_helpdesk_auto_resolve_parent_when_children_resolved", False))


def _require_text(field: str, value: object, max_length: int) -> None:
	if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
		frappe.throw(
			_("{0} must contain 1 to {1} characters.").format(field, max_length),
			frappe.ValidationError,
		)
