# Copyright (c) 2026, Ascra Technologies LLP and contributors

"""Permission-filtered role hub navigation for the MCX demo."""

from __future__ import annotations

from urllib.parse import quote

import frappe
from frappe import _
from helpdesk.utils import is_agent, is_agent_manager

from mcx_helpdesk.showcase_config import showcase_enabled

INTERNAL_ROLES = {
	"Agent",
	"Agent Manager",
	"Sales User",
	"Sales Manager",
	"Report Manager",
	"System Manager",
}


def _href(target_type: str, target: str) -> str:
	if target_type == "Helpdesk Route":
		return {
			"Dashboard": "/helpdesk/dashboard",
			"TicketsAgent": "/helpdesk/tickets",
			"AgentKnowledgeBase": "/helpdesk/kb",
			"SupervisorBoard": "/helpdesk/supervisor-board",
			"Home": "/helpdesk/home",
		}.get(target, "")
	if target_type == "Query Report":
		return f"/app/query-report/{quote(target, safe='')}"
	if target_type == "DocType List":
		return "/app/" + frappe.scrub(target).replace("_", "-")
	if target_type == "Desk Page":
		return "/app/" + frappe.scrub(target).replace("_", "-")
	return ""


def _visible_items(roles: set[str]) -> list[dict]:
	rows = frappe.get_list(
		"MCX Navigation Item",
		filters={"enabled": 1},
		fields=[
			"name",
			"label",
			"section",
			"description",
			"activity",
			"target_type",
			"target",
			"action_label",
			"sequence",
		],
		order_by="sequence asc, label asc",
		limit_page_length=0,
	)
	if not rows:
		return []

	role_rows = frappe.get_all(
		"MCX Navigation Role",
		filters={"parent": ["in", [row.name for row in rows]], "parenttype": "MCX Navigation Item"},
		fields=["parent", "role"],
		limit_page_length=0,
	)
	roles_by_parent: dict[str, set[str]] = {}
	for role_row in role_rows:
		roles_by_parent.setdefault(role_row.parent, set()).add(role_row.role)

	items = []
	agent = is_agent()
	for row in rows:
		allowed_roles = roles_by_parent.get(row.name, set())
		if not roles.intersection(allowed_roles):
			continue
		if row.target_type == "Helpdesk Route" and (not agent or (row.target == "SupervisorBoard" and not is_agent_manager())):
			continue
		if row.target_type == "Helpdesk Route" and row.target == "AgentKnowledgeBase" and not frappe.has_permission("HD Article", "read"):
			continue
		if row.target_type == "Desk Page" and not frappe.get_cached_doc("Page", row.target).is_permitted():
			continue
		href = _href(row.target_type, row.target)
		if not href:
			continue
		if row.target_type == "DocType List" and not frappe.has_permission(row.target, "read"):
			continue
		if row.target_type == "Query Report" and not frappe.get_doc("Report", row.target).is_permitted():
			continue
		items.append(
			{
				"label": _(row.label),
				"section": row.section,
				"description": _(row.description),
				"activity": _(row.activity),
				"href": href,
				"action_label": _(row.action_label),
				"sequence": row.sequence,
			}
		)
	return items


@frappe.whitelist(methods=["GET"])
def get_role_hub() -> dict:
	"""Return configured launch links for the signed-in internal role."""
	roles = set(frappe.get_roles())
	if frappe.session.user == "Administrator":
		roles.add("System Manager")
	if not roles.intersection(INTERNAL_ROLES):
		frappe.throw(_("This workspace is available to MCX internal users only."), frappe.PermissionError)

	items = _visible_items(roles)
	sections: list[dict] = []
	by_section: dict[str, dict] = {}
	for item in items:
		section_label = item.pop("section", None) or "MCX Operations"
		section = by_section.get(section_label)
		if section is None:
			section = {"key": frappe.scrub(section_label), "label": _(section_label), "items": []}
			by_section[section_label] = section
			sections.append(section)
		section["items"].append(item)

	return {
		"role_label": _role_label(roles),
		"intro": _(
			"Use this role-specific launchpad to run the MCX service-desk demonstration. "
			"Every link is backed by the same server-side permissions as the destination."
		),
		"sections": sections,
		"walkthrough": "/app/mcx-demo-walkthrough" if showcase_enabled() else None,
	}


def _role_label(roles: set[str]) -> str:
	for role in ("System Manager", "Agent Manager", "Sales Manager", "Sales User", "Report Manager", "Agent"):
		if role in roles:
			return _(role)
	return _("Internal user")
