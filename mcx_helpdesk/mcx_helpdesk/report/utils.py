# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Shared helpers for MCX MIS Script Reports (SOW §3.2)."""

from __future__ import annotations

import json
from datetime import timedelta

import frappe
from frappe import _
from frappe.query_builder import DocType, Order
from frappe.query_builder.functions import Avg, Count
from frappe.utils import add_days, getdate, nowdate
from helpdesk.utils import get_agents_team, is_agent
from pypika import Case

MAX_RANGE_DAYS = 366
DETAIL_LIMIT = 1000
PERMISSION_SCOPE_LIMIT = 5000

def get_catalogue() -> list[dict]:
	"""SOW §3.2 catalogue. Built at call time so labels translate per request."""
	return [
	{
		"sow_no": 1,
		"name": "Ticket Volume and Trend",
		"content": _("Volume by channel, department, issue, sub-issue and office tier"),
		"users": _("Management, Support leads"),
		"available": True,
	},
	{
		"sow_no": 2,
		"name": "SLA Compliance",
		"content": _("Response and resolution performance against priority TAT targets"),
		"users": _("Management, Vendor governance"),
		"available": True,
	},
	{
		"sow_no": 3,
		"name": "Escalation and Breach",
		"content": _("Tickets escalated or breached, by level, department and cause"),
		"users": _("Department heads"),
		"available": True,
	},
	{
		"sow_no": 4,
		"name": "Ageing and Backlog",
		"content": _("Open tickets by age bucket and owner"),
		"users": _("Support leads"),
		"available": True,
	},
	{
		"sow_no": 5,
		"name": "Team Workload",
		"content": _("Tickets per user and department; throughput and turnaround"),
		"users": _("Supervisors"),
		"available": True,
	},
	{
		"sow_no": 6,
		"name": "Member 360 History",
		"content": _("Ticket history and current status for a member"),
		"users": _("Support, Sales"),
		"available": True,
	},
	{
		"sow_no": 7,
		"name": "Top Issues and Repeat Queries",
		"content": _("Most frequent issues; FAQ candidates for the knowledge base"),
		"users": _("Support leads, Knowledge admins"),
		"available": True,
	},
	{
		"sow_no": 8,
		"name": "Revoked Tickets and Child-Ticket Tracker",
		"content": _("Revocations with reason; status of child tickets across departments"),
		"users": _("Compliance, Department heads"),
		"available": True,
	},
	{
		"sow_no": 9,
		"name": "Sales Relationship Report",
		"content": _("Mapped-member queries and prospective-member pipeline"),
		"users": _("Sales team"),
		"available": True,
	},
	{
		"sow_no": 10,
		"name": "Daily Agenda and EOD Status",
		"content": _("Agenda items planned vs. closed by end of day"),
		"users": _("Supervisors"),
			"available": True,
	},
	{
		"sow_no": 11,
		"name": "Meetings Calendar",
		"content": _("Upcoming and past meetings with follow-ups"),
		"users": _("Sales, Support"),
			"available": True,
	},
	{
		"sow_no": 12,
		"name": "Audit, Access and Retention",
		"content": _("Who viewed, exported or changed what; retention and legal hold"),
		"users": _("Compliance, InfoSec"),
		"available": True,
	},
	{
		"sow_no": 13,
		"name": "AI Effectiveness",
		"content": _("Classification corrections, reply draft usage and summary volume"),
		"users": _("Product owner"),
		"available": True,
	},
	{
		"sow_no": 14,
		"name": "Incident, RCA and Channel Health",
		"content": _("System incidents, RCA timelines and ingestion health by channel"),
		"users": _("IT management, IT operations"),
		"available": True,
	},
]


def get_helpdesk_catalogue() -> list[dict]:
	"""Official Helpdesk Script Reports — keep visible for the client demo."""
	return [
		{
			"sow_no": None,
			"name": "Ticket Analytics",
			"content": _("Tickets by type, priority, status, source, assigned agent or contact, over time"),
			"users": _("Agents, managers"),
			"available": True,
		},
		{
			"sow_no": None,
			"name": "Ticket Summary",
			"content": _("Counts and first-response averages by status for a period"),
			"users": _("Agents, managers"),
			"available": True,
		},
		{
			"sow_no": None,
			"name": "First Response Time for Tickets",
			"content": _("Average first-response duration by day"),
			"users": _("Support leads"),
			"available": True,
		},
		{
			"sow_no": None,
			"name": "Support Hour Distribution",
			"content": _("When tickets arrive, by time-of-day slot"),
			"users": _("Support leads"),
			"available": True,
		},
		{
			"sow_no": None,
			"name": "Ticket-Search Analysis",
			"content": _("Which ticket subjects hit the knowledge base, and how well"),
			"users": _("Knowledge admins"),
			"available": True,
		},
	]


def require_report_access() -> None:
	roles = set(frappe.get_roles())
	if not roles.intersection({"Agent", "Agent Manager", "System Manager"}) and frappe.session.user != "Administrator":
		frappe.throw(_("Not permitted to run this report."), frappe.PermissionError)
	if not frappe.has_permission("HD Ticket", "read"):
		frappe.throw(_("Not permitted to read tickets."), frappe.PermissionError)


def require_sales_report_access() -> None:
	roles = set(frappe.get_roles())
	if not roles.intersection({"Sales User", "Sales Manager", "System Manager"}) and frappe.session.user != "Administrator":
		frappe.throw(_("Not permitted to run the Sales Relationship Report."), frappe.PermissionError)


def require_catalogue_access() -> None:
	roles = set(frappe.get_roles())
	if not roles.intersection(
		{"Agent", "Agent Manager", "Sales User", "Sales Manager", "System Manager"}
	) and frappe.session.user != "Administrator":
		frappe.throw(_("Not permitted to view the MIS catalogue."), frappe.PermissionError)


def parse_filters(filters) -> frappe._dict:
	filters = frappe._dict(filters or {})
	from_date = _date_filter(filters, "from_date") or getdate(add_days(nowdate(), -30))
	to_date = _date_filter(filters, "to_date") or getdate(nowdate())
	if to_date < from_date:
		frappe.throw(_("To Date cannot be before From Date."), frappe.ValidationError)
	if (to_date - from_date).days > MAX_RANGE_DAYS:
		frappe.throw(
			_("Date range cannot exceed {0} days.").format(MAX_RANGE_DAYS),
			frappe.ValidationError,
		)
	filters.from_date = from_date
	filters.to_date = to_date
	filters.department = _str_filter(filters, "department")
	filters.customer = _str_filter(filters, "customer")
	filters.group_by = _str_filter(filters, "group_by") or "Daily"
	filters.tracker = _str_filter(filters, "tracker") or "Both"
	return filters


def col(label: str, fieldname: str, fieldtype: str = "Data", width: int = 140, options: str | None = None) -> dict:
	row = {
		"label": _(label),
		"fieldname": fieldname,
		"fieldtype": fieldtype,
		"width": width,
	}
	if options:
		row["options"] = options
	return row


def _str_filter(filters, key: str) -> str | None:
	val = filters.get(key)
	if val in (None, ""):
		return None
	if not isinstance(val, str):
		frappe.throw(_("{0} must be a string.").format(key), frappe.ValidationError)
	return val


def _date_filter(filters, key: str):
	val = filters.get(key)
	if val in (None, ""):
		return None
	if not isinstance(val, str) and not hasattr(val, "year"):
		frappe.throw(_("{0} must be a date.").format(key), frappe.ValidationError)
	try:
		return getdate(val)
	except Exception:
		frappe.throw(_("{0} must be a valid date.").format(key), frappe.ValidationError)


def period_cond(ticket, filters):
	start = filters.from_date
	end = filters.to_date + timedelta(days=1)
	visible_names = [
		row.name
		for row in _visible_ticket_rows(
			{"creation": ["between", [start, end]], **({"agent_group": filters.department} if filters.department else {})},
			["name"],
		)
	]
	if not visible_names:
		return ticket.name == "__no_permission_visible_tickets__"
	return ticket.name.isin(visible_names)


def _visible_ticket_rows(filters: dict, fields: list[str]) -> list[frappe._dict]:
	"""Apply Helpdesk's per-agent team and assignment rules before report reads."""
	user = frappe.session.user
	base_filters = dict(filters)
	query_fields = list(dict.fromkeys([*fields, "_assign"]))
	if user == "Administrator" or "System Manager" in frappe.get_roles(user) or not is_agent(user):
		rows = frappe.get_list(
			"HD Ticket",
			filters=base_filters,
			fields=query_fields,
			limit_page_length=PERMISSION_SCOPE_LIMIT + 1,
			ignore_permissions=False,
		)
	else:
		settings = frappe.get_single("HD Settings")
		teams = get_agents_team(user)
		team_names = [team.team_name for team in teams]
		unrestricted = not settings.restrict_tickets_by_agent_group or any(
			team.ignore_restrictions for team in teams
		)
		if unrestricted:
			rows = frappe.get_list(
				"HD Ticket",
				filters=base_filters,
				fields=query_fields,
				limit_page_length=PERMISSION_SCOPE_LIMIT + 1,
				ignore_permissions=False,
			)
		else:
			rows_by_name = {}
			team_filters = dict(base_filters)
			if team_names:
				team_filters["agent_group"] = ["in", team_names]
				for row in frappe.get_list(
					"HD Ticket",
					filters=team_filters,
					fields=query_fields,
					limit_page_length=PERMISSION_SCOPE_LIMIT + 1,
					ignore_permissions=False,
				):
					rows_by_name[row.name] = row
			if settings.do_not_restrict_tickets_without_an_agent_group:
				without_team_filters = dict(base_filters)
				without_team_filters["agent_group"] = ["is", "not set"]
				for row in frappe.get_list(
					"HD Ticket",
					filters=without_team_filters,
					fields=query_fields,
					limit_page_length=PERMISSION_SCOPE_LIMIT + 1,
					ignore_permissions=False,
				):
					rows_by_name[row.name] = row
			assigned_filters = dict(base_filters)
			assigned_filters["_assign"] = ["like", f"%{user}%"]
			for row in frappe.get_list(
				"HD Ticket",
				filters=assigned_filters,
				fields=query_fields,
				limit_page_length=PERMISSION_SCOPE_LIMIT + 1,
				ignore_permissions=False,
			):
				try:
					assignees = json.loads(row.get("_assign") or "[]")
				except (TypeError, ValueError):
					assignees = []
				if isinstance(assignees, list) and user in assignees:
					rows_by_name[row.name] = row
			rows = list(rows_by_name.values())
	if len(rows) > PERMISSION_SCOPE_LIMIT:
		frappe.throw(
			_("More than {0} permission-visible tickets match. Narrow the date range or department.").format(
				PERMISSION_SCOPE_LIMIT
			),
			frappe.ValidationError,
		)
	return [frappe._dict({field: row.get(field) for field in fields}) for row in rows]


def dept_label(value) -> str:
	if not value:
		return _("No Department")
	if isinstance(value, str) and value.endswith(" Team"):
		return value[:-5].strip() or value
	return value or _("No Department")


def _has(field: str) -> bool:
	return frappe.db.has_column("HD Ticket", field)


def empty_chart():
	return None


def enforce_detail_limit(rows: list, report_label: str) -> list:
	if len(rows) > DETAIL_LIMIT:
		frappe.throw(
			_("More than {0} rows match the {1} report. Narrow the filters and retry.").format(
				DETAIL_LIMIT, report_label
			),
			frappe.ValidationError,
		)
	return rows


def bar_chart(labels: list, values: list, name: str):
	if not labels:
		return empty_chart()
	return {
		"data": {
			"labels": labels[:20],
			"datasets": [{"name": name, "values": values[:20]}],
		},
		"type": "bar",
		"colors": ["#7561A8"],
	}


def run_ticket_volume(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	group = filters.group_by
	label = {
		"Daily": _("Day"),
		"Weekly": _("Week"),
		"Monthly": _("Month"),
		"Department": _("Department"),
		"Channel": _("Channel"),
		"Issue Type": _("Issue Type"),
		"Sub Issue": _("Sub Issue"),
		"Office Tier": _("Office Tier"),
	}.get(group)
	if not label:
		frappe.throw(_("Unknown Group By: {0}").format(group), frappe.ValidationError)
	fields = ["name", "creation", "agent_group"]
	for optional_field in (
		"via_customer_portal",
		"email_account",
		"ticket_type",
		"sub_issue_type",
		"mcx_office_tier",
	):
		if _has(optional_field):
			fields.append(optional_field)
	visible = _visible_ticket_rows(
		filters={
			"creation": ["between", [filters.from_date, filters.to_date + timedelta(days=1)]],
			**({"agent_group": filters.department} if filters.department else {}),
		},
		fields=fields,
	)
	intake_channels = {}
	if group == "Channel" and visible and frappe.db.exists("DocType", "MCX Intake Event"):
		intake = DocType("MCX Intake Event")
		for receipt in (
			frappe.qb.from_(intake)
			.select(intake.ticket, intake.channel)
			.where(intake.ticket.isin([row.name for row in visible]))
			.run(as_dict=True)
		):
			intake_channels.setdefault(receipt.ticket, receipt.channel)
	counts: dict[str, int] = {}
	for row in visible:
		row["source_channel"] = intake_channels.get(row.name)
		bucket = _volume_bucket(row, group)
		counts[bucket] = counts.get(bucket, 0) + 1
	rows = [{"bucket": bucket, "tickets": count} for bucket, count in counts.items()]
	rows.sort(key=lambda row: row["bucket"] if group in ("Daily", "Weekly", "Monthly") else (-row["tickets"], row["bucket"]))
	columns = [
		col(label, "bucket", width=200),
		col("Tickets", "tickets", "Int", 100),
	]
	chart = bar_chart([row["bucket"] for row in rows], [row["tickets"] for row in rows], _("Tickets"))
	if len(rows) > 1 and group in ("Daily", "Weekly", "Monthly"):
		chart["type"] = "line"
	return columns, rows, None, chart


def _volume_bucket(row, group: str) -> str:
	if group == "Daily":
		return getdate(row.creation).isoformat()
	if group == "Weekly":
		iso = getdate(row.creation).isocalendar()
		return f"{iso.year}-W{iso.week:02d}"
	if group == "Monthly":
		return getdate(row.creation).strftime("%b %Y")
	if group == "Department":
		return dept_label(row.get("agent_group"))
	if group == "Channel":
		if row.get("source_channel") in {"API", "Phone"}:
			return row.source_channel
		if row.get("via_customer_portal"):
			return _("Portal")
		return _("Email") if row.get("email_account") else _("Desk")
	if group == "Issue Type":
		return row.get("ticket_type") or _("Unspecified")
	if group == "Sub Issue":
		field = "sub_issue_type" if _has("sub_issue_type") else "ticket_type"
		return row.get(field) or _("Unspecified")
	if group == "Office Tier":
		field = "mcx_office_tier" if _has("mcx_office_tier") else "agent_group"
		return row.get(field) or _("Unspecified")
	return _("Unspecified")


def run_sla_compliance(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	cond = period_cond(ticket, filters) & ticket.sla.isnotnull()
	rows = (
		frappe.qb.from_(ticket)
		.select(
			ticket.priority.as_("priority"),
			Count(ticket.name).as_("tracked"),
			Count(Case().when(ticket.agreement_status == "Fulfilled", ticket.name).else_(None)).as_(
				"fulfilled"
			),
			Count(Case().when(ticket.agreement_status == "Failed", ticket.name).else_(None)).as_(
				"breached"
			),
			Avg(ticket.first_response_time / 3600).as_("avg_first_response_hrs"),
			Avg(ticket.resolution_time / 86400).as_("avg_resolution_days"),
		)
		.where(cond)
		.groupby(ticket.priority)
		.orderby(Count(ticket.name), order=Order.desc)
		.run(as_dict=True)
	)
	for row in rows:
		row["priority"] = row.get("priority") or _("None")
		tracked = row.tracked or 0
		row["sla_pct"] = round((row.fulfilled or 0) / tracked * 100, 1) if tracked else None
		row["avg_first_response_hrs"] = (
			round(float(row.avg_first_response_hrs), 1) if row.avg_first_response_hrs else None
		)
		row["avg_resolution_days"] = (
			round(float(row.avg_resolution_days), 1) if row.avg_resolution_days else None
		)
	columns = [
		col("Priority", "priority", "Link", 140, "HD Ticket Priority"),
		col("SLA Tracked", "tracked", "Int", 110),
		col("Fulfilled", "fulfilled", "Int", 100),
		col("Breached", "breached", "Int", 100),
		col("SLA %", "sla_pct", "Percent", 90),
		col("Avg First Response (hrs)", "avg_first_response_hrs", "Float", 160),
		col("Avg Resolution (days)", "avg_resolution_days", "Float", 160),
	]
	chart = bar_chart([r.priority for r in rows], [r.sla_pct or 0 for r in rows], _("SLA %"))
	return columns, rows, None, chart


def run_escalation_and_breach(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	cond = period_cond(ticket, filters)
	if _has("mcx_sla_breach_escalated"):
		cond = cond & (
			(ticket.agreement_status == "Failed") | (ticket.mcx_sla_breach_escalated == 1)
		)
	else:
		cond = cond & (ticket.agreement_status == "Failed")
	query = (
		frappe.qb.from_(ticket)
		.select(
			ticket.name.as_("ticket"),
			ticket.subject,
			ticket.priority,
			ticket.agent_group.as_("department"),
			ticket.status,
			ticket.agreement_status,
		)
		.where(cond)
		.orderby(ticket.modified, order=Order.desc)
		.limit(DETAIL_LIMIT + 1)
	)
	if _has("mcx_sla_risk_level"):
		query = query.select(ticket.mcx_sla_risk_level.as_("risk_level"))
	if _has("mcx_sla_breach_escalated"):
		query = query.select(ticket.mcx_sla_breach_escalated.as_("escalated"))
	rows = enforce_detail_limit(query.run(as_dict=True), _("Escalation and Breach"))
	for row in rows:
		row["department"] = dept_label(row.get("department"))
		row["cause"] = _escalation_cause(row)
	columns = [
		col("Ticket", "ticket", "Link", 110, "HD Ticket"),
		col("Subject", "subject", "Data", 280),
		col("Priority", "priority", "Data", 100),
		col("Department", "department", width=140),
		col("Status", "status", width=110),
		col("SLA", "agreement_status", width=120),
		col("Cause", "cause", width=180),
	]
	return columns, rows, None, None


def _escalation_cause(row: dict) -> str:
	if row.get("escalated"):
		return _("Escalated")
	if row.get("agreement_status") == "Failed":
		return _("SLA breached")
	level = row.get("risk_level")
	if level:
		return _("SLA {0}").format(level)
	return _("Attention required")


def run_ageing_and_backlog(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	query_filters = {"status_category": "Open"}
	if filters.department:
		query_filters["agent_group"] = filters.department
	visible = _visible_ticket_rows(query_filters, ["name", "creation", "agent_group", "_assign"])
	today = getdate(nowdate())
	order = ["0–1 day", "1–3 days", "3–7 days", "7–14 days", "14–30 days", "30+ days"]
	counts: dict[tuple[str, str, str], int] = {}
	for row in visible:
		days = max((today - getdate(row.creation)).days, 0)
		bucket = (
			"0–1 day" if days < 1 else
			"1–3 days" if days < 3 else
			"3–7 days" if days < 7 else
			"7–14 days" if days < 14 else
			"14–30 days" if days < 30 else "30+ days"
		)
		try:
			assignees = json.loads(row.get("_assign") or "[]")
		except (TypeError, ValueError):
			assignees = []
		if not isinstance(assignees, list) or not assignees:
			assignees = [_("Unassigned")]
		for assignee in assignees:
			key = (bucket, dept_label(row.get("agent_group")), assignee)
			counts[key] = counts.get(key, 0) + 1
	rows = [
		{"age_bucket": bucket, "department": department, "owner": owner, "open_tickets": count}
		for (bucket, department, owner), count in sorted(
			counts.items(), key=lambda item: (order.index(item[0][0]), item[0][1], item[0][2])
		)
	]
	columns = [
		col("Age Bucket", "age_bucket", width=120),
		col("Department", "department", width=160),
		col("Owner", "owner", "Link", 220, "User"),
		col("Open Tickets", "open_tickets", "Int", 120),
	]
	totals: dict[str, int] = {}
	for row in rows:
		age_bucket = row["age_bucket"]
		totals[age_bucket] = totals.get(age_bucket, 0) + (row["open_tickets"] or 0)
	order = ["0–1 day", "1–3 days", "3–7 days", "7–14 days", "14–30 days", "30+ days"]
	chart = bar_chart(
		[b for b in order if b in totals],
		[totals[b] for b in order if b in totals],
		_("Open"),
	)
	return columns, rows, None, chart


def run_team_workload(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	visible = _visible_ticket_rows(
		filters={
			"creation": ["between", [filters.from_date, filters.to_date + timedelta(days=1)]],
			**({"agent_group": filters.department} if filters.department else {}),
		},
		fields=["name", "agent_group", "status_category", "resolution_time", "_assign"],
	)
	workload: dict[tuple[str, str], dict] = {}
	for row in visible:
		try:
			assignees = json.loads(row.get("_assign") or "[]")
		except (TypeError, ValueError):
			assignees = []
		if not isinstance(assignees, list) or not assignees:
			assignees = [_("Unassigned")]
		for assignee in assignees:
			key = (assignee, dept_label(row.get("agent_group")))
			group = workload.setdefault(
				key,
				{"agent": assignee, "department": key[1], "created": 0, "still_open": 0, "resolved": 0, "resolution_days": []},
			)
			group["created"] += 1
			if row.status_category == "Open":
				group["still_open"] += 1
			if row.status_category == "Resolved":
				group["resolved"] += 1
			if row.resolution_time is not None:
				group["resolution_days"].append(float(row.resolution_time) / 86400)
	rows = []
	for group in workload.values():
		times = group.pop("resolution_days")
		group["avg_resolution_days"] = round(sum(times) / len(times), 1) if times else None
		rows.append(group)
	rows.sort(key=lambda row: (-row["created"], row["department"], row["agent"]))
	columns = [
		col("Assigned Agent", "agent", width=200),
		col("Department", "department", width=180),
		col("Created", "created", "Int", 100),
		col("Still Open", "still_open", "Int", 110),
		col("Resolved", "resolved", "Int", 100),
		col("Avg Resolution (days)", "avg_resolution_days", "Float", 160),
	]
	chart = bar_chart([row["department"] for row in rows], [row["created"] for row in rows], _("Created"))
	return columns, rows, None, chart


def run_member_360(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	if not filters.customer:
		frappe.throw(_("Select a Member (Customer) to run this report."), frappe.ValidationError)
	ticket = DocType("HD Ticket")
	if not frappe.has_permission("HD Customer", "read", doc=filters.customer):
		frappe.throw(_("You cannot read this member."), frappe.PermissionError)
	member_filters = {"customer": filters.customer, "creation": ["<", add_days(filters.to_date, 1)]}
	if filters.department:
		member_filters["agent_group"] = filters.department
	names = [row.name for row in _visible_ticket_rows(member_filters, ["name"])]
	cond = ticket.name.isin(names) if names else ticket.name == "__no_visible_ticket__"
	query = (
		frappe.qb.from_(ticket)
		.select(
			ticket.name.as_("ticket"),
			ticket.subject,
			ticket.status,
			ticket.priority,
			ticket.ticket_type,
			ticket.agent_group.as_("department"),
			ticket.creation,
			ticket.resolution_date,
		)
		.where(cond)
		.orderby(ticket.creation, order=Order.desc)
		.limit(DETAIL_LIMIT + 1)
	)
	rows = enforce_detail_limit(query.run(as_dict=True), _("Member 360 History"))
	for row in rows:
		row["department"] = dept_label(row.get("department"))
	columns = [
		col("Ticket", "ticket", "Link", 110, "HD Ticket"),
		col("Subject", "subject", width=260),
		col("Status", "status", width=110),
		col("Priority", "priority", width=100),
		col("Issue Type", "ticket_type", "Link", 160, "HD Ticket Type"),
		col("Department", "department", width=140),
		col("Created", "creation", "Datetime", 160),
		col("Resolved On", "resolution_date", "Datetime", 160),
	]
	from mcx_helpdesk.mcx_helpdesk.report.evidence import member_activity

	columns.extend([
		col("Activity Time", "event_time", "Datetime", 160),
		col("Activity", "event_type"),
		col("Recorded By", "event_actor"),
		col("Conversation or Status Change", "event_content", width=420),
	])
	return columns, member_activity(rows, filters), _("Shows activity recorded in the selected dates and visible to your role."), None


def run_top_issues(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	issue = ticket.ticket_type
	sub = ticket.sub_issue_type if _has("sub_issue_type") else None
	selects = [
		issue.as_("issue_type"),
		Count(ticket.name).as_("tickets"),
		Count(ticket.customer).distinct().as_("members"),
	]
	group = [issue]
	if sub is not None:
		selects.insert(1, sub.as_("sub_issue"))
		group.append(sub)
	rows = (
		frappe.qb.from_(ticket)
		.select(*selects)
		.where(period_cond(ticket, filters))
		.groupby(*group)
		.orderby(Count(ticket.name), order=Order.desc)
		.limit(50)
		.run(as_dict=True)
	)
	for row in rows:
		row["issue_type"] = row.get("issue_type") or _("Unclassified")
		if "sub_issue" in row:
			row["sub_issue"] = row.get("sub_issue") or _("—")
	columns = [col("Issue Type", "issue_type", "Link", 200, "HD Ticket Type")]
	if sub is not None:
		columns.append(col("Sub Issue", "sub_issue", width=180))
	columns.extend(
		[
			col("Tickets", "tickets", "Int", 100),
			col("Members", "members", "Int", 100),
		]
	)
	chart = bar_chart([r.issue_type for r in rows], [r.tickets for r in rows], _("Tickets"))
	return columns, rows, None, chart


def run_revoked_and_child(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	mode = filters.tracker
	rows: list[dict] = []
	if mode in ("Both", "Revoked"):
		revoked_cond = period_cond(ticket, filters) & (ticket.status == "Revoked")
		revoked_q = (
			frappe.qb.from_(ticket)
			.select(
				ticket.name.as_("ticket"),
				ticket.subject,
				ticket.customer,
				ticket.agent_group.as_("department"),
				ticket.modified.as_("when"),
			)
			.where(revoked_cond)
			.orderby(ticket.modified, order=Order.desc)
			.limit(DETAIL_LIMIT + 1)
		)
		if _has("mcx_status_reason"):
			revoked_q = revoked_q.select(ticket.mcx_status_reason.as_("reason"))
		if _has("mcx_revocation_approver"):
			revoked_q = revoked_q.select(ticket.mcx_revocation_approver.as_("approver"))
		if _has("mcx_revocation_outcome"):
			revoked_q = revoked_q.select(ticket.mcx_revocation_outcome.as_("outcome"))
		for row in enforce_detail_limit(revoked_q.run(as_dict=True), _("Revoked Tickets")):
			row["kind"] = _("Revoked")
			row["department"] = dept_label(row.get("department"))
			row["parent_ticket"] = None
			row["approver"] = None
			row["approval_outcome"] = None
			row["decision_reason"] = None
			rows.append(row)
	if rows and frappe.db.exists("DocType", "MCX Ticket Approval"):
		revoked_names = [row["ticket"] for row in rows if row["kind"] == _("Revoked")]
		if revoked_names:
			approvals = frappe.get_list(
				"MCX Ticket Approval",
				filters={"ticket": ["in", revoked_names], "action": "Revoke"},
				fields=["ticket", "status", "decided_by", "decision_reason"],
				order_by="requested_on desc",
				limit_page_length=DETAIL_LIMIT + 1,
				ignore_permissions=False,
			)
			approval_by_ticket = {}
			for approval in enforce_detail_limit(approvals, _("Revocation Approval")):
				approval_by_ticket.setdefault(approval.ticket, approval)
			revocation_approval_required = (
				frappe.db.get_single_value("MCX Lifecycle Settings", "require_revoke_approval")
				if frappe.db.exists("DocType", "MCX Lifecycle Settings")
				else False
			)
			for row in rows:
				if row["kind"] != _("Revoked"):
					continue
				approval = approval_by_ticket.get(row["ticket"])
				if approval:
					row["approver"] = approval.decided_by
					row["approval_outcome"] = approval.status
					row["decision_reason"] = approval.decision_reason
				else:
					row["approval_outcome"] = (
						_("Missing approval record") if revocation_approval_required else _("Not required")
					)
	if mode in ("Both", "Child") and _has("parent_ticket"):
		child_cond = period_cond(ticket, filters) & ticket.parent_ticket.isnotnull()
		child_q = (
			frappe.qb.from_(ticket)
			.select(
				ticket.name.as_("ticket"),
				ticket.subject,
				ticket.customer,
				ticket.agent_group.as_("department"),
				ticket.status,
				ticket.parent_ticket,
				ticket.modified.as_("when"),
			)
			.where(child_cond)
			.orderby(ticket.modified, order=Order.desc)
			.limit(DETAIL_LIMIT + 1)
		)
		for row in enforce_detail_limit(child_q.run(as_dict=True), _("Child-Ticket Tracker")):
			row["kind"] = _("Child")
			row["department"] = dept_label(row.get("department"))
			row["reason"] = None
			rows.append(row)
	rows.sort(key=lambda r: r.get("when") or "", reverse=True)
	rows = enforce_detail_limit(rows, _("Revoked Tickets and Child-Ticket Tracker"))
	columns = [
		col("Kind", "kind", width=90),
		col("Ticket", "ticket", "Link", 110, "HD Ticket"),
		col("Subject", "subject", width=240),
		col("Member", "customer", "Link", 160, "HD Customer"),
		col("Department", "department", width=140),
		col("Reason", "reason", width=200),
		col("Approver", "approver", "Link", 200, "User"),
		col("Approval Outcome", "approval_outcome", width=140),
		col("Decision Reason", "decision_reason", width=220),
		col("Parent Ticket", "parent_ticket", "Link", 120, "HD Ticket"),
		col("When", "when", "Datetime", 160),
	]
	return columns, rows, None, None


def run_sales_relationship(filters=None):
	require_sales_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	customer = DocType("HD Customer")
	roles = set(frappe.get_roles())
	is_sales_manager = bool(roles.intersection({"Sales Manager", "System Manager"})) or (
		frappe.session.user == "Administrator"
	)
	if not frappe.db.has_column("HD Customer", "mcx_sales_owner"):
		return _sales_relationship_empty()
	customer_query = frappe.qb.from_(customer).select(customer.name)
	if not is_sales_manager:
		customer_query = customer_query.where(customer.mcx_sales_owner == frappe.session.user)
	if filters.customer:
		customer_query = customer_query.where(customer.name == filters.customer)
	member_names = customer_query.limit(PERMISSION_SCOPE_LIMIT + 1).run(pluck="name")
	if len(member_names) > PERMISSION_SCOPE_LIMIT:
		frappe.throw(_("Too many mapped members. Narrow the Member filter."), frappe.ValidationError)
	rows = []
	if member_names:
		has_crm_org = frappe.db.has_column("HD Customer", "mcx_crm_organization")
		selects = [
			ticket.customer.as_("member"),
			Count(ticket.name).as_("tickets"),
			Count(Case().when(ticket.status_category == "Open", ticket.name).else_(None)).as_("open"),
			Count(Case().when(ticket.status_category == "Resolved", ticket.name).else_(None)).as_("resolved"),
			customer.mcx_sales_owner.as_("sales_owner"),
		]
		group_fields = [ticket.customer, customer.mcx_sales_owner]
		if has_crm_org:
			selects.append(customer.mcx_crm_organization.as_("organization"))
			group_fields.append(customer.mcx_crm_organization)
		query = (
			frappe.qb.from_(ticket)
			.left_join(customer)
			.on(ticket.customer == customer.name)
			.select(*selects)
			.where(
				(ticket.creation >= filters.from_date)
				& (ticket.creation < filters.to_date + timedelta(days=1))
				& ticket.customer.isin(member_names)
			)
			.groupby(*group_fields)
			.orderby(Count(ticket.name), order=Order.desc)
			.limit(PERMISSION_SCOPE_LIMIT)
		)
		rows.extend(query.run(as_dict=True))
	if "crm" in frappe.get_installed_apps():
		lead_filters = {} if is_sales_manager else {"lead_owner": frappe.session.user}
		if filters.customer:
			lead_filters["name"] = filters.customer
		leads = frappe.get_list(
			"CRM Lead",
			filters=lead_filters,
			fields=["name", "lead_name", "organization", "status", "lead_owner", "modified"],
			order_by="modified desc",
			limit_page_length=501,
			ignore_permissions=False,
		)
		if len(leads) > 500:
			frappe.throw(_("More than 500 permission-visible prospects match. Narrow the Member filter."), frappe.ValidationError)
		if not is_sales_manager:
			leads = [lead for lead in leads if lead.lead_owner == frappe.session.user]
		for lead in leads:
			rows.append(
				{
					"record_type": _("Prospect"),
					"member": lead.name,
					"organization": lead.organization,
					"sales_owner": lead.lead_owner,
					"tickets": 0,
					"open": 0,
					"resolved": 0,
					"pipeline_status": lead.status,
				}
			)
	for row in rows:
		if row.get("record_type") != _("Prospect"):
			row["record_type"] = _("Member")
			row["pipeline_status"] = None
	if len(rows) > PERMISSION_SCOPE_LIMIT:
		frappe.throw(
			_("More than {0} sales records match. Narrow the Member filter.").format(
				PERMISSION_SCOPE_LIMIT
			),
			frappe.ValidationError,
		)
	columns = [
		col("Record Type", "record_type", width=100),
		col("Member / Prospect", "member", width=220),
		col("Tickets", "tickets", "Int", 100),
		col("Open", "open", "Int", 90),
		col("Resolved", "resolved", "Int", 100),
		col("Sales Owner", "sales_owner", "Link", 220, "User"),
		col("Pipeline Status", "pipeline_status", width=160),
	]
	columns.insert(2, col("Organization", "organization", width=200))
	chart = bar_chart(
		[row.get("member") for row in rows if row.get("record_type") == _("Member")],
		[row.get("tickets") for row in rows if row.get("record_type") == _("Member")],
		_("Tickets"),
	)
	return columns, rows, None, chart


def _sales_relationship_empty():
	columns = [
		col("Record Type", "record_type", width=100),
		col("Member / Prospect", "member", width=220),
		col("Organization", "organization", width=200),
		col("Tickets", "tickets", "Int", 100),
		col("Open", "open", "Int", 90),
		col("Resolved", "resolved", "Int", 100),
		col("Sales Owner", "sales_owner", "Link", 220, "User"),
		col("Pipeline Status", "pipeline_status", width=160),
	]
	return columns, [], _("No mapped Members are available for sales reporting."), None
