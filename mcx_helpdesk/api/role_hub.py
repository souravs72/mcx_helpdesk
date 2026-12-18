# Copyright (c) 2026, Ascra Technologies LLP and contributors

"""Role-aware launch data for the MCX Desk demo."""

from __future__ import annotations

import frappe
from frappe import _

INTERNAL_ROLES = {"Agent", "Agent Manager", "Sales User", "Sales Manager", "Report Manager", "System Manager"}


def _item(label: str, description: str, activity: str, href: str, action_label: str = "Open") -> dict:
	return {
		"label": _(label),
		"description": _(description),
		"activity": _(activity),
		"href": href,
		"action_label": _(action_label),
	}


def _section(key: str, label: str, items: list[dict]) -> dict:
	return {"key": key, "label": _(label), "items": items}


def _agent_items() -> list[dict]:
	return [
		_item("Ticket queue", "Work assigned tickets, reply to members and update status.", "Handle tickets visible to your Helpdesk team and assignments.", "/helpdesk/tickets", "Open queue"),
		_item("Knowledge base", "Find approved articles and maintain support answers where permitted.", "Use verified guidance while responding to members.", "/helpdesk/kb", "Open knowledge base"),
		_item("MCX reports", "Review operational MIS reports for the ticket data you can access.", "Monitor volume, SLA, backlog, workload and issue trends.", "/app/mcx-mis-catalogue", "Open reports"),
		_item("Problems", "Track recurring incidents and root-cause investigations.", "Create and update problem records within your role permissions.", "/app/mcx-problem", "Open problems"),
		_item("Change requests", "Follow the change approval and implementation record.", "Create or review changes according to the configured approval path.", "/app/mcx-change-request", "Open changes"),
	]


def _manager_items() -> list[dict]:
	return [
		_item("Team operations", "Manage agents, teams, assignment and Helpdesk configuration.", "Balance queues, review team performance and maintain service settings.", "/helpdesk/agents", "Open agents"),
		_item("Lifecycle approvals", "Review close, revoke and reassignment requests with an audit trail.", "Approve or reject pending requests as the configured approver.", "/app/mcx-ticket-approval", "Open approvals"),
		_item("SLA and escalation controls", "Tune warning thresholds and escalation rules for the demo.", "Maintain response and resolution governance for support teams.", "/app/mcx-sla-alert-settings", "Open SLA settings"),
		_item("MIS catalogue", "Open all reports enabled for the current role.", "Review manager reports and prepare evidence for the client walkthrough.", "/app/mcx-mis-catalogue", "Open catalogue"),
	]


def _sales_items(manager: bool = False) -> list[dict]:
	items = [
		_item("Sales workspace", "Work with mapped members, CRM prospects, agenda items and internal notes.", "See only mapped member activity and record sales follow-up outcomes.", "/app/mcx-sales-workspace", "Open workspace"),
		_item("CRM leads", "Review prospective members and preserve their CRM interaction history.", "Qualify prospects and convert an onboarded lead into a mapped member.", "/crm/leads", "Open CRM leads"),
		_item("Sales relationship report", "Review mapped-member queries and prospective-member pipeline.", "Use owner-scoped reporting for member and prospect conversations.", "/app/query-report/Sales%20Relationship%20Report", "Open report"),
	]
	if manager:
		items.append(_item("Team agenda summary", "Review agenda completion across sales owners.", "Coach owners using aggregate outcomes without exposing another owner's private notes.", "/app/mcx-sales-workspace", "Open team view"))
	return items


@frappe.whitelist(methods=["GET"])
def get_role_hub() -> dict:
	"""Return only the launch links and activities allowed for the current role."""
	roles = set(frappe.get_roles())
	if frappe.session.user == "Administrator":
		roles.add("System Manager")
	if not roles.intersection(INTERNAL_ROLES):
		frappe.throw(_("This workspace is available to MCX internal users only."), frappe.PermissionError)

	if "System Manager" in roles:
		role_label = _("System Manager")
		sections = [
			_section("support", "Support operations", _agent_items()),
			_section("management", "Management controls", _manager_items()),
			_section("sales", "Sales and member relationships", _sales_items(manager=True)),
			_section(
				"platform",
				"Platform and delivery",
				[
					_item("Report Builder", "Create no-code reports using Frappe's native builder.", "Design reusable views without changing application code.", "/app/report"),
					_item("Scheduled reports", "Configure permission-aware PDF, Excel, CSV or HTML delivery.", "Schedule delivery only for recipients who have report access.", "/app/auto-email-report"),
					_item("AI settings", "Configure classification, reply suggestions and summaries.", "Enable AI features only after provider and secret settings are reviewed.", "/app/mcx-ai-settings"),
					_item("Helpdesk home", "Open the standard Helpdesk dashboard and live ticket experience.", "Demonstrate the standard agent interface and SLA state.", "/helpdesk/home"),
				],
			),
		]
	elif "Sales Manager" in roles:
		role_label = _("Sales Manager")
		sections = [_section("sales", "Sales and member relationships", _sales_items(manager=True)), _section("reporting", "Reporting", [_manager_items()[-1]])]
	elif "Sales User" in roles:
		role_label = _("Sales User")
		sections = [_section("sales", "Sales and member relationships", _sales_items())]
	elif "Agent Manager" in roles:
		role_label = _("Agent Manager")
		sections = [_section("support", "Support operations", _agent_items()), _section("management", "Management controls", _manager_items())]
	elif "Report Manager" in roles:
		role_label = _("Report Manager")
		sections = [_section("reporting", "Reporting and delivery", [
			_item("Report Builder", "Create no-code reports using Frappe's native builder.", "Design reusable views where the referenced DocType permissions allow it.", "/app/report"),
			_item("Scheduled reports", "Configure permission-aware PDF, Excel, CSV or HTML delivery.", "Schedule delivery only for recipients who have report access.", "/app/auto-email-report"),
		])]
	else:
		role_label = _("Agent")
		sections = [_section("support", "Support operations", _agent_items())]

	return {
		"role_label": role_label,
		"intro": _("Use this role-specific launchpad to run the MCX service-desk demonstration. Every link is backed by the same server-side permissions as the destination.")
			if role_label
			else _("Use the links below to run the MCX demo."),
		"sections": sections,
	}
