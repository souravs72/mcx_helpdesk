# Copyright (c) 2026, Ascra Technologies LLP and contributors

"""Idempotent, client-editable role hub navigation defaults."""

from __future__ import annotations

import frappe

from mcx_helpdesk.showcase_config import showcase_enabled


_DEFAULTS = [
    {
        "label": "Live Queue", "section": "Management controls",
        "description": "Monitor active tickets and approaching SLA deadlines.",
        "activity": "Review queue priorities and team workload.",
        "target_type": "Helpdesk Route", "target": "SupervisorBoard",
        "action_label": "Open live queue", "sequence": 55,
        "roles": ["Agent Manager", "System Manager"],
    },
	{
		"label": "Ticket queue",
		"section": "Support operations",
		"description": "Work assigned tickets, reply to members and update status.",
		"activity": "Handle tickets visible to your Helpdesk team and assignments.",
		"target_type": "Helpdesk Route",
		"target": "TicketsAgent",
		"action_label": "Open queue",
		"sequence": 10,
		"roles": ["Agent", "Agent Manager", "System Manager"],
	},
	{
		"label": "Knowledge base",
		"section": "Support operations",
		"description": "Find approved articles and maintain support answers where permitted.",
		"activity": "Use verified guidance while responding to members.",
		"target_type": "Helpdesk Route",
		"target": "AgentKnowledgeBase",
		"action_label": "Open knowledge base",
		"sequence": 20,
		"roles": ["Agent", "Agent Manager", "System Manager"],
	},
	{
		"label": "MCX reports",
		"section": "Support operations",
		"description": "Review operational MIS reports for the ticket data you can access.",
		"activity": "Monitor volume, SLA, backlog, workload and issue trends.",
		"target_type": "Desk Page",
		"target": "mcx-mis-catalogue",
		"action_label": "Open reports",
		"sequence": 30,
		"roles": ["Agent", "Agent Manager", "System Manager"],
	},
	{
		"label": "Problems",
		"section": "Support operations",
		"description": "Track recurring incidents and root-cause investigations.",
		"activity": "Create and update problem records within your role permissions.",
		"target_type": "DocType List",
		"target": "MCX Problem",
		"action_label": "Open problems",
		"sequence": 40,
		"roles": ["Agent", "Agent Manager", "System Manager"],
	},
	{
		"label": "Change requests",
		"section": "Support operations",
		"description": "Follow the change approval and implementation record.",
		"activity": "Create or review changes according to the configured approval path.",
		"target_type": "DocType List",
		"target": "MCX Change Request",
		"action_label": "Open changes",
		"sequence": 50,
		"roles": ["Agent", "Agent Manager", "System Manager"],
	},
	{
		"label": "Team operations",
		"section": "Management controls",
		"description": "Manage agents, teams, assignment and Helpdesk configuration.",
		"activity": "Balance queues, review team performance and maintain service settings.",
		"target_type": "DocType List",
		"target": "HD Agent",
		"action_label": "Open agents",
		"sequence": 60,
		"roles": ["Agent Manager", "System Manager"],
	},
	{
		"label": "Lifecycle approvals",
		"section": "Management controls",
		"description": "Review close, revoke and reassignment requests with an audit trail.",
		"activity": "Approve or reject pending requests as the configured approver.",
		"target_type": "DocType List",
		"target": "MCX Ticket Approval",
		"action_label": "Open approvals",
		"sequence": 70,
		"roles": ["Agent Manager", "System Manager"],
	},
	{
		"label": "SLA and escalation controls",
		"section": "Management controls",
		"description": "Tune warning thresholds and escalation rules for the demo.",
		"activity": "Maintain response and resolution governance for support teams.",
		"target_type": "DocType List",
		"target": "MCX SLA Alert Settings",
		"action_label": "Open SLA settings",
		"sequence": 80,
		"roles": ["Agent Manager", "System Manager"],
	},
	{
		"label": "Sales workspace",
		"section": "Sales and member relationships",
		"description": "Work with mapped members, CRM prospects, agenda items and internal notes.",
		"activity": "See only mapped member activity and record sales follow-up outcomes.",
		"target_type": "Desk Page",
		"target": "mcx-sales-workspace",
		"action_label": "Open workspace",
		"sequence": 90,
		"roles": ["Sales User", "Sales Manager", "System Manager"],
	},
	{
		"label": "CRM leads",
		"section": "Sales and member relationships",
		"description": "Review prospective members and preserve their CRM interaction history.",
		"activity": "Qualify prospects and convert an onboarded lead into a mapped member.",
		"target_type": "DocType List",
		"target": "CRM Lead",
		"action_label": "Open CRM leads",
		"sequence": 100,
		"roles": ["Sales User", "Sales Manager", "System Manager"],
	},
	{
		"label": "Team agenda summary",
		"section": "Sales and member relationships",
		"description": "Review agenda completion across sales owners.",
		"activity": "Coach owners using aggregate outcomes without exposing another owner's private notes.",
		"target_type": "Desk Page",
		"target": "mcx-sales-workspace",
		"action_label": "Open team view",
		"sequence": 105,
		"roles": ["Sales Manager", "System Manager"],
	},
	{
		"label": "Sales relationship report",
		"section": "Sales and member relationships",
		"description": "Review mapped-member queries and prospective-member pipeline.",
		"activity": "Use owner-scoped reporting for member and prospect conversations.",
		"target_type": "Query Report",
		"target": "Sales Relationship Report",
		"action_label": "Open report",
		"sequence": 110,
		"roles": ["Sales User", "Sales Manager", "System Manager"],
	},
	{
		"label": "Report Builder",
		"section": "Reporting and delivery",
		"description": "Create no-code reports using Frappe's native builder.",
		"activity": "Design reusable views where the referenced DocType permissions allow it.",
		"target_type": "DocType List",
		"target": "Report",
		"action_label": "Open report builder",
		"sequence": 120,
		"roles": ["Report Manager", "System Manager"],
	},
	{
		"label": "Scheduled reports",
		"section": "Reporting and delivery",
		"description": "Configure permission-aware PDF, Excel, CSV or HTML delivery.",
		"activity": "Schedule delivery only for recipients who have report access.",
		"target_type": "DocType List",
		"target": "Auto Email Report",
		"action_label": "Open scheduled reports",
		"sequence": 130,
		"roles": ["Report Manager", "System Manager"],
	},
	{
		"label": "AI settings",
		"section": "Platform and delivery",
		"description": "Configure classification, reply suggestions and summaries.",
		"activity": "Enable AI features only after provider and secret settings are reviewed.",
		"target_type": "DocType List",
		"target": "MCX AI Settings",
		"action_label": "Open AI settings",
		"sequence": 140,
		"roles": ["System Manager"],
	},
]



_CONFIGURATION_DEFAULTS = [
    {
        "label": label, "section": "Configuration", "description": description,
        "activity": "Manage the configured service process using standard Frappe forms.",
        "target_type": "DocType List", "target": target, "action_label": "Configure",
        "sequence": 200 + index, "roles": roles,
    }
    for index, (label, target, description, roles) in enumerate([
        ("Navigation", "MCX Navigation Item", "Choose launch links, sections, roles and ordering.", ["System Manager"]),
        ("Lifecycle settings", "MCX Lifecycle Settings", "Configure approval requirements for ticket actions.", ["System Manager", "Agent Manager"]),
        ("Escalation settings", "MCX Escalation Settings", "Configure escalation timing and recipients.", ["System Manager", "Agent Manager"]),
        ("Classification rules", "MCX Classification Rule", "Maintain classification and routing rules.", ["System Manager", "Agent Manager"]),
        ("Service workflows", "MCX Service Workflow", "Maintain service automation conditions and actions.", ["System Manager", "Agent Manager"]),
        ("Issue categories", "HD Ticket Type", "Maintain the issue types used by your support teams.", ["System Manager", "Agent Manager"]),
        ("Sub issue categories", "HD Sub Issue Type", "Maintain dependent sub issue choices.", ["System Manager", "Agent Manager"]),
    ])
]


def ensure_navigation_defaults() -> None:
	"""Seed defaults once; subsequent client edits are preserved."""
	_ensure_governance_links()
	if not frappe.db.get_default("mcx_sales_catalogue_v1"):
		if frappe.db.exists("Role", "Sales User") and not frappe.db.exists("MCX Navigation Item", "Sales reports"):
			frappe.get_doc({
				"doctype": "MCX Navigation Item", "label": "Sales reports",
				"section": "Sales and member relationships", "sequence": 115,
				"description": "Review member relationships, meetings and agenda outcomes.",
				"activity": "Open a report to choose dates and filters.",
				"target_type": "Desk Page", "target": "mcx-mis-catalogue",
				"action_label": "Open reports",
				"roles": [{"role": role} for role in ("Sales User", "Sales Manager") if frappe.db.exists("Role", role)],
			}).insert(ignore_permissions=True, set_name="Sales reports")
			frappe.db.set_default("mcx_sales_catalogue_v1", "1")
	if frappe.db.get_default("mcx_navigation_defaults_v1"):
		return
	for item in _DEFAULTS + _CONFIGURATION_DEFAULTS:
		if item["target_type"] == "DocType List" and not frappe.db.exists("DocType", item["target"]):
			continue
		if frappe.db.exists("MCX Navigation Item", item["label"]):
			continue
		doc = frappe.get_doc({"doctype": "MCX Navigation Item", **{k: v for k, v in item.items() if k != "roles"}})
		doc.extend("roles", [{"role": role} for role in item["roles"]])
		doc.insert(ignore_permissions=True, set_name=item["label"])

	frappe.db.set_default("mcx_navigation_defaults_v1", "1")



def _ensure_governance_links():
	if frappe.db.get_default("mcx_governance_links_v1"):
		return
	for index, (target, label, description) in enumerate((
		("MCX Retention Policy", "Retention policies", "Set archive age by ticket type and queue an archive run."),
		("MCX Legal Hold", "Legal holds", "Place or release a hold with a documented reason."),
		("MCX Ticket Archive", "Ticket archives", "Review protected ticket and conversation snapshots."),
		("MCX Reporting Evidence", "Reporting evidence", "Record reviewed outcomes and external observations."),
		("MCX AI Outcome", "AI outcomes", "Inspect classification and reply events."),
	)):
		if frappe.db.exists("MCX Navigation Item", label):
			continue
		frappe.get_doc({
			"doctype": "MCX Navigation Item", "label": label, "section": "Records governance",
			"description": description, "activity": description, "sequence": 240 + index,
			"target_type": "DocType List", "target": target, "action_label": "Open",
			"roles": [{"role": "System Manager"}],
		}).insert(ignore_permissions=True, set_name=label)
	frappe.db.set_default("mcx_governance_links_v1", "1")


def ensure_helpdesk_shortcuts():
	"""Add shortcuts through Frappe's site customization layer."""
	import json

	from frappe.desk.doctype.custom_workspace.custom_workspace import (
		apply_customization,
		get_customization,
		upsert_content_customization,
	)

	key = "mcx_helpdesk_workspace_overlay_v2"
	if frappe.db.get_default(key) or not frappe.db.exists("Workspace", "Helpdesk"):
		return
	workspace = frappe.get_doc("Workspace", "Helpdesk")
	if not workspace.standard:
		return
	customization = get_customization(workspace.name)
	if customization:
		apply_customization(workspace, customization)
	content = json.loads(workspace.content or "[]")
	shortcuts = [
		{"label": "Operations", "type": "URL", "url": "/helpdesk/operations"},
		{"label": "Reports", "type": "URL", "url": "/helpdesk/reports"},
		{"label": "Sales Workspace", "type": "Page", "link_to": "mcx-sales-workspace"},
	]
	if showcase_enabled():
		shortcuts.append({"label": "Demo Walkthrough", "type": "Page", "link_to": "mcx-demo-walkthrough"})
	existing = {row.label for row in workspace.shortcuts}
	additions = [shortcut for shortcut in shortcuts if shortcut["label"] not in existing]
	for shortcut in reversed(additions):
		content.insert(1, {"type": "shortcut", "data": {"shortcut_name": shortcut["label"], "col": 4}})
	if additions:
		upsert_content_customization(workspace.name, content, {"shortcut": additions})
	frappe.db.set_default(key, "1")
