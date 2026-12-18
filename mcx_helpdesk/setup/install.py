# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from mcx_helpdesk.constants import ISSUE_TYPES, LEGACY_TEAMS, SUB_ISSUE_TYPES


def ensure_custom_fields():
	fields = {
			"HD Ticket": [
				{
					"fieldname": "sub_issue_type",
					"label": "Sub Issue Type",
					"fieldtype": "Link",
					"options": "HD Sub Issue Type",
					"insert_after": "ticket_type",
					"depends_on": "eval:doc.ticket_type",
					"in_list_view": 1,
					"in_standard_filter": 1,
				},
				{
					"fieldname": "parent_ticket",
					"label": "Parent Ticket",
					"fieldtype": "Link",
					"options": "HD Ticket",
					"insert_after": "ticket_split_from",
					"in_standard_filter": 1,
					"search_index": 1,
					"hidden": 1,
					"description": "Internal child ticket. Hidden from the customer portal.",
				},
				{
					"fieldname": "mcx_status_reason",
					"label": "Status Reason",
					"fieldtype": "Small Text",
					"insert_after": "status",
					"hidden": 1,
					"permlevel": 8,
					"report_hide": 1,
					"print_hide": 1,
					"read_only": 1,
					"no_copy": 1,
					"description": "Last revoke or reopen reason. Shown as an internal comment.",
				},
				{
					"fieldname": "mcx_office_tier",
					"label": "Office",
					"fieldtype": "Select",
					"options": "\nFront Office\nMiddle Office\nBack Office",
					"insert_after": "agent_group",
					"permlevel": 8,
					"in_standard_filter": 0,
					"in_list_view": 0,
					"description": "Front / Middle / Back Office. Independent of Department.",
				},
			]
		}
	if "crm" in frappe.get_installed_apps():
		fields["HD Customer"] = [
			{
				"fieldname": "crm_organization",
				"label": "CRM Organization",
				"fieldtype": "Link",
				"options": "CRM Organization",
				"insert_after": "domain",
				"in_standard_filter": 1,
				"unique": 1,
				"description": "Sales organization for this member. One member per organization.",
			}
		]
	create_custom_fields(fields, ignore_validate=True)


def ensure_custom_field_metadata():
	"""Ensure Custom Field rows keep metadata that create_custom_fields will not update."""
	if frappe.db.exists("Custom Field", "HD Ticket-sub_issue_type"):
		frappe.db.set_value(
			"Custom Field",
			"HD Ticket-sub_issue_type",
			{
				"depends_on": "eval:doc.ticket_type",
				"link_filters": "[]",
				"in_list_view": 1,
				"in_standard_filter": 1,
			},
		)
	if frappe.db.exists("Custom Field", "HD Ticket-mcx_status_reason"):
		frappe.db.set_value(
			"Custom Field",
			"HD Ticket-mcx_status_reason",
			{
				"permlevel": 8,
				"report_hide": 1,
				"print_hide": 1,
				"read_only": 1,
				"hidden": 1,
				"no_copy": 1,
			},
		)
	if frappe.db.exists("Custom Field", "HD Ticket-mcx_office_tier"):
		frappe.db.set_value(
			"Custom Field",
			"HD Ticket-mcx_office_tier",
			{
				"permlevel": 8,
				"in_standard_filter": 0,
				"in_list_view": 0,
				"hidden": 0,
				"read_only": 0,
				"options": "\nFront Office\nMiddle Office\nBack Office",
			},
		)
	if frappe.db.exists("Custom Field", "HD Customer-crm_organization"):
		frappe.db.set_value(
			"Custom Field",
			"HD Customer-crm_organization",
			{
				"unique": 1,
				"in_standard_filter": 1,
			},
		)


def ensure_labels():
	labels = {
		"HD Ticket-agent_group": "Department",
		"HD Ticket-ticket_type": "Issue Type",
		"HD Ticket-agent_group_name": "Department Name",
	}
	for key, label in labels.items():
		doctype, fieldname = key.split("-", 1)
		setter_name = f"{doctype}-{fieldname}-label"
		if frappe.db.exists("Property Setter", setter_name):
			frappe.db.set_value("Property Setter", setter_name, "value", label)
			continue
		frappe.make_property_setter(
			{
				"doctype": doctype,
				"fieldname": fieldname,
				"property": "label",
				"value": label,
				"property_type": "Data",
			},
			ignore_validate=True,
		)


def ensure_issue_types():
	for name, priority, _team in ISSUE_TYPES:
		if frappe.db.exists("HD Ticket Type", name):
			continue
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket Type",
				"priority": priority,
				"is_system": 0,
			}
		)
		doc.name = name
		doc.insert(ignore_permissions=True)


def ensure_sub_issue_types():
	for sub_name, issue_type in SUB_ISSUE_TYPES:
		if not frappe.db.exists("HD Ticket Type", issue_type):
			continue
		if frappe.db.exists("HD Sub Issue Type", sub_name):
			continue
		frappe.get_doc(
			{
				"doctype": "HD Sub Issue Type",
				"sub_issue_name": sub_name,
				"issue_type": issue_type,
			}
		).insert(ignore_permissions=True)


def ensure_ticket_template_field():
	"""Add Issue Type + Sub Issue Type to the Default new-ticket form (in order)."""
	if not frappe.db.exists("HD Ticket Template", "Default"):
		return
	template = frappe.get_doc("HD Ticket Template", "Default")
	existing = {row.fieldname: row for row in template.fields}

	specs = [
		{
			"fieldname": "ticket_type",
			"idx": 1,
			"placeholder": "Select issue type",
			"required": 0,
			"visible_to": "Everyone",
		},
		{
			"fieldname": "sub_issue_type",
			"idx": 2,
			"placeholder": "Select sub issue",
			"required": 0,
			"visible_to": "Everyone",
		},
		{
			"fieldname": "mcx_office_tier",
			"idx": 3,
			"placeholder": "Select office",
			"required": 0,
			"visible_to": "Agents",
		},
	]

	changed = False
	for spec in specs:
		if spec["fieldname"] in existing:
			row = existing[spec["fieldname"]]
			if (
				row.idx != spec["idx"]
				or row.placeholder != spec["placeholder"]
				or row.visible_to != spec["visible_to"]
			):
				row.idx = spec["idx"]
				row.placeholder = spec["placeholder"]
				row.visible_to = spec["visible_to"]
				changed = True
			continue
		template.append(
			"fields",
			{
				"fieldname": spec["fieldname"],
				"placeholder": spec["placeholder"],
				"required": spec["required"],
				"idx": spec["idx"],
				"visible_to": spec["visible_to"],
			},
		)
		changed = True

	if changed:
		template.save(ignore_permissions=True)


def ensure_sub_issue_field_dependency():
	"""Ensure cascading filter script exists (fixture is primary source)."""
	script_name = "Field Dependency-ticket_type-sub_issue_type"
	if frappe.db.exists("HD Form Script", script_name):
		return

	try:
		from helpdesk.api.settings.field_dependency import create_update_field_dependency
	except ImportError:
		return

	from collections import defaultdict

	mapping: dict[str, list[str]] = defaultdict(list)
	for sub_name, issue_type in SUB_ISSUE_TYPES:
		mapping[issue_type].append(sub_name)

	fields_criteria = {
		"display": {"enabled": True, "value": [{"label": "Any", "value": "Any"}]},
		"mandatory": {"enabled": False, "value": []},
	}

	create_update_field_dependency(
		"ticket_type",
		"sub_issue_type",
		frappe.as_json(dict(mapping)),
		True,
		frappe.as_json(fields_criteria),
	)


def disable_legacy_teams():
	for team in LEGACY_TEAMS:
		if frappe.db.exists("HD Team", team):
			frappe.db.set_value("HD Team", team, "disabled", 1)


def ensure_user(email: str, full_name: str, password: str = "demo@123"):
	if frappe.db.exists("User", email):
		return
	parts = full_name.split(None, 1)
	first_name = parts[0]
	last_name = parts[1] if len(parts) > 1 else ""
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name,
			"last_name": last_name,
			"full_name": full_name,
			"send_welcome_email": 0,
			"user_type": "System User",
		}
	)
	user.new_password = password
	user.insert(ignore_permissions=True)
	user.add_roles("Agent", "Desk User")


def ensure_agent(email: str, full_name: str):
	if frappe.db.exists("HD Agent", email):
		return
	frappe.get_doc(
		{
			"doctype": "HD Agent",
			"user": email,
			"agent_name": full_name,
		}
	).insert(ignore_permissions=True)


def ensure_team(name: str, users: list[str]):
	if frappe.db.exists("HD Team", name):
		doc = frappe.get_doc("HD Team", name)
		doc.disabled = 0
		doc.users = []
	else:
		doc = frappe.get_doc({"doctype": "HD Team", "team_name": name, "disabled": 0})

	for user in users:
		doc.append("users", {"user": user})

	doc.save(ignore_permissions=True)


def configure_email_account():
	"""Point incoming mail at HD Ticket."""
	for account in frappe.get_all("Email Account", filters={"enable_incoming": 1}, pluck="name"):
		doc = frappe.get_doc("Email Account", account)
		if doc.append_to == "HD Ticket":
			continue
		doc.append_to = "HD Ticket"
		doc.save(ignore_permissions=True)


def configure_hd_settings():
	"""Apply MCX Helpdesk HD Settings defaults (idempotent)."""
	settings = frappe.get_doc("HD Settings", "HD Settings")
	changed = False

	if not settings.default_ticket_type or not frappe.db.exists(
		"HD Ticket Type", settings.default_ticket_type
	):
		settings.default_ticket_type = "IT - Portal Access"
		changed = True

	desired = {
		"default_priority": "Medium",
		"send_acknowledgement_email": 1,
		"restrict_tickets_by_agent_group": 1,
		"assign_within_team": 1,
		"setup_complete": 1,
		"enable_reply_email_via_agent": 1,
	}

	for field, value in desired.items():
		if settings.get(field) == value:
			continue
		settings.set(field, value)
		changed = True

	if changed:
		settings.save(ignore_permissions=True)


def ensure_default_sla():
	"""Ensure Default SLA exists and tracks response + resolution."""
	try:
		from helpdesk.setup.install import add_default_holiday_list, add_default_sla, add_default_ticket_priorities
	except ImportError:
		return

	add_default_ticket_priorities()
	add_default_holiday_list()

	if not frappe.db.exists("HD Service Level Agreement", "Default"):
		add_default_sla()
		return

	sla = frappe.get_doc("HD Service Level Agreement", "Default")
	changed = False

	for field, value in {
		"enabled": 1,
		"default_sla": 1,
		"apply_sla_for_resolution": 1,
		"holiday_list": "Default",
	}.items():
		if sla.get(field) != value:
			sla.set(field, value)
			changed = True

	expected_priorities = {
		"Low": (86400, 259200),
		"Medium": (28800, 86400),
		"High": (3600, 14400),
		"Urgent": (1800, 7200),
	}
	existing = {row.priority: row for row in sla.priorities}
	for priority, (response_time, resolution_time) in expected_priorities.items():
		row = existing.get(priority)
		if not row:
			sla.append(
				"priorities",
				{
					"priority": priority,
					"response_time": response_time,
					"resolution_time": resolution_time,
					"default_priority": 1 if priority == "Medium" else 0,
				},
			)
			changed = True
			continue
		if row.response_time != response_time or row.resolution_time != resolution_time:
			row.response_time = response_time
			row.resolution_time = resolution_time
			changed = True

	if not sla.support_and_resolution:
		for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]:
			sla.append(
				"support_and_resolution",
				{
					"workday": day,
					"start_time": "10:00:00",
					"end_time": "18:00:00",
				},
			)
		changed = True

	if changed:
		sla.save(ignore_permissions=True)


def ensure_revoked_status():
	"""Terminal status for agent revoke. Customers still see Closed."""
	values = {
		"color": "Red",
		"enabled": 1,
		"category": "Resolved",
		"different_view": 1,
		"label_customer": "Closed",
	}
	if frappe.db.exists("HD Ticket Status", "Revoked"):
		frappe.db.set_value("HD Ticket Status", "Revoked", values)
		return
	frappe.get_doc(
		{
			"doctype": "HD Ticket Status",
			"label_agent": "Revoked",
			**values,
			"order": 5,
		}
	).insert(ignore_permissions=True)
