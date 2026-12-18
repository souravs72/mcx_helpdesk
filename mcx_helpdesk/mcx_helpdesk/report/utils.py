# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Shared helpers for MCX MIS Script Reports (SOW §3.2)."""

from __future__ import annotations

from datetime import timedelta

import frappe
from frappe import _
from frappe.query_builder import DocType, Order
from frappe.query_builder.functions import Avg, Count, Date, Function
from frappe.utils import add_days, getdate, nowdate
from helpdesk.utils import is_agent
from pypika import Case

MAX_RANGE_DAYS = 366
DETAIL_LIMIT = 1000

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
		"content": _("All tickets, replies and status history for a member"),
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
		"available": False,
	},
	{
		"sow_no": 11,
		"name": "Meetings Calendar",
		"content": _("Upcoming and past meetings with follow-ups"),
		"users": _("Sales, Support"),
		"available": False,
	},
	{
		"sow_no": 12,
		"name": "Audit, Access and Retention",
		"content": _("Who viewed, exported or changed what; retention and legal hold"),
		"users": _("Compliance, InfoSec"),
		"available": False,
	},
	{
		"sow_no": 13,
		"name": "AI Effectiveness",
		"content": _("Classification accuracy and reply-suggestion acceptance rate"),
		"users": _("Product owner"),
		"available": False,
	},
	{
		"sow_no": 14,
		"name": "Incident, RCA and Channel Health",
		"content": _("System incidents, RCA timelines and ingestion health by channel"),
		"users": _("IT management, IT operations"),
		"available": False,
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
	if not is_agent() and frappe.session.user != "Administrator":
		frappe.throw(_("Not permitted to run this report."), frappe.PermissionError)
	if not frappe.has_permission("HD Ticket", "read"):
		frappe.throw(_("Not permitted to read tickets."), frappe.PermissionError)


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
	cond = (ticket.creation >= start) & (ticket.creation < end)
	if filters.department:
		cond = cond & (ticket.agent_group == filters.department)
	return cond


def channel_case(ticket):
	return (
		Case()
		.when(ticket.via_customer_portal == 1, "Portal")
		.when(ticket.email_account.isnotnull(), "Email")
		.else_("Desk")
	)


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


def bar_chart(labels: list, values: list, name: str):
	if not labels:
		return empty_chart()
	return {
		"data": {
			"labels": labels[:20],
			"datasets": [{"name": name, "values": values[:20]}],
		},
		"type": "bar",
	}


def run_ticket_volume(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	group = filters.group_by
	group_expr, label = _volume_group_expr(ticket, group)
	query = (
		frappe.qb.from_(ticket)
		.select(group_expr.as_("bucket"), Count(ticket.name).as_("tickets"))
		.where(period_cond(ticket, filters))
		.groupby(group_expr)
	)
	if group in ("Daily", "Weekly", "Monthly"):
		query = query.orderby(group_expr)
	else:
		query = query.orderby(Count(ticket.name), order=Order.desc)
	rows = query.limit(200).run(as_dict=True)
	for row in rows:
		row["bucket"] = dept_label(row.get("bucket")) if group == "Department" else (row.get("bucket") or _("Unspecified"))
	columns = [
		col(label, "bucket", width=200),
		col("Tickets", "tickets", "Int", 100),
	]
	chart = bar_chart([r.bucket for r in rows], [r.tickets for r in rows], _("Tickets"))
	if group in ("Daily", "Weekly", "Monthly"):
		chart["type"] = "line"
	return columns, rows, None, chart


def _volume_group_expr(ticket, group: str):
	# DATE_FORMAT formats are bound args, same as helpdesk.api.ticket_stats.
	# LiteralValue("'%Y-%m-%d'") puts %Y into the SQL string and Python % formatting raises.
	sub_issue = (
		(ticket.sub_issue_type, _("Sub Issue"))
		if _has("sub_issue_type")
		else (ticket.ticket_type, _("Issue Type"))
	)
	office = (
		(ticket.mcx_office_tier, _("Office Tier"))
		if _has("mcx_office_tier")
		else (ticket.agent_group, _("Department"))
	)
	allowed = {
		"Daily": (Date(ticket.creation), _("Day")),
		"Weekly": (Function("DATE_FORMAT", ticket.creation, "%x-%v"), _("Week")),
		"Monthly": (Function("DATE_FORMAT", ticket.creation, "%b %Y"), _("Month")),
		"Department": (ticket.agent_group, _("Department")),
		"Channel": (channel_case(ticket), _("Channel")),
		"Issue Type": (ticket.ticket_type, _("Issue Type")),
		"Sub Issue": sub_issue,
		"Office Tier": office,
	}
	if group not in allowed:
		frappe.throw(_("Unknown Group By: {0}").format(group), frappe.ValidationError)
	return allowed[group]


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
		.limit(DETAIL_LIMIT)
	)
	if _has("mcx_sla_risk_level"):
		query = query.select(ticket.mcx_sla_risk_level.as_("risk_level"))
	if _has("mcx_sla_breach_escalated"):
		query = query.select(ticket.mcx_sla_breach_escalated.as_("escalated"))
	rows = query.run(as_dict=True)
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
	ticket = DocType("HD Ticket")
	age = Function("DATEDIFF", Function("CURDATE"), Date(ticket.creation))
	bucket = (
		Case()
		.when(age < 1, "0–1 day")
		.when(age < 3, "1–3 days")
		.when(age < 7, "3–7 days")
		.when(age < 14, "7–14 days")
		.when(age < 30, "14–30 days")
		.else_("30+ days")
	)
	cond = ticket.status_category == "Open"
	if filters.department:
		cond = cond & (ticket.agent_group == filters.department)
	rows = (
		frappe.qb.from_(ticket)
		.select(
			bucket.as_("age_bucket"),
			ticket.agent_group.as_("department"),
			Count(ticket.name).as_("open_tickets"),
		)
		.where(cond)
		.groupby(bucket, ticket.agent_group)
		.orderby(bucket)
		.run(as_dict=True)
	)
	for row in rows:
		row["department"] = dept_label(row.get("department"))
	columns = [
		col("Age Bucket", "age_bucket", width=120),
		col("Department", "department", width=160),
		col("Open Tickets", "open_tickets", "Int", 120),
	]
	totals: dict[str, int] = {}
	for row in rows:
		totals[row.age_bucket] = totals.get(row.age_bucket, 0) + (row.open_tickets or 0)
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
	ticket = DocType("HD Ticket")
	cond = period_cond(ticket, filters)
	rows = (
		frappe.qb.from_(ticket)
		.select(
			ticket.agent_group.as_("department"),
			Count(ticket.name).as_("created"),
			Count(Case().when(ticket.status_category == "Open", ticket.name).else_(None)).as_(
				"still_open"
			),
			Count(Case().when(ticket.status_category == "Resolved", ticket.name).else_(None)).as_(
				"resolved"
			),
			Avg(ticket.resolution_time / 86400).as_("avg_resolution_days"),
		)
		.where(cond)
		.groupby(ticket.agent_group)
		.orderby(Count(ticket.name), order=Order.desc)
		.run(as_dict=True)
	)
	for row in rows:
		row["department"] = dept_label(row.get("department"))
		row["avg_resolution_days"] = (
			round(float(row.avg_resolution_days), 1) if row.avg_resolution_days else None
		)
	columns = [
		col("Department", "department", width=180),
		col("Created", "created", "Int", 100),
		col("Still Open", "still_open", "Int", 110),
		col("Resolved", "resolved", "Int", 100),
		col("Avg Resolution (days)", "avg_resolution_days", "Float", 160),
	]
	chart = bar_chart([r.department for r in rows], [r.created for r in rows], _("Created"))
	return columns, rows, None, chart


def run_member_360(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	if not filters.customer:
		frappe.throw(_("Select a Member (Customer) to run this report."), frappe.ValidationError)
	ticket = DocType("HD Ticket")
	cond = period_cond(ticket, filters) & (ticket.customer == filters.customer)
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
		.limit(DETAIL_LIMIT)
	)
	if _has("parent_ticket"):
		query = query.select(ticket.parent_ticket)
	rows = query.run(as_dict=True)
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
	if _has("parent_ticket"):
		columns.append(col("Parent Ticket", "parent_ticket", "Link", 120, "HD Ticket"))
	return columns, rows, None, None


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
			.limit(DETAIL_LIMIT)
		)
		if _has("mcx_status_reason"):
			revoked_q = revoked_q.select(ticket.mcx_status_reason.as_("reason"))
		for row in revoked_q.run(as_dict=True):
			row["kind"] = _("Revoked")
			row["department"] = dept_label(row.get("department"))
			row["parent_ticket"] = None
			rows.append(row)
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
			.limit(DETAIL_LIMIT)
		)
		for row in child_q.run(as_dict=True):
			row["kind"] = _("Child")
			row["department"] = dept_label(row.get("department"))
			row["reason"] = None
			rows.append(row)
	rows.sort(key=lambda r: r.get("when") or "", reverse=True)
	columns = [
		col("Kind", "kind", width=90),
		col("Ticket", "ticket", "Link", 110, "HD Ticket"),
		col("Subject", "subject", width=240),
		col("Member", "customer", "Link", 160, "HD Customer"),
		col("Department", "department", width=140),
		col("Reason", "reason", width=200),
		col("Parent Ticket", "parent_ticket", "Link", 120, "HD Ticket"),
		col("When", "when", "Datetime", 160),
	]
	return columns, rows, None, None


def run_sales_relationship(filters=None):
	require_report_access()
	filters = parse_filters(filters)
	ticket = DocType("HD Ticket")
	customer = DocType("HD Customer")
	has_org = frappe.db.has_column("HD Customer", "crm_organization")
	query = (
		frappe.qb.from_(ticket)
		.left_join(customer)
		.on(ticket.customer == customer.name)
		.select(
			ticket.customer.as_("member"),
			Count(ticket.name).as_("tickets"),
			Count(Case().when(ticket.status_category == "Open", ticket.name).else_(None)).as_(
				"open"
			),
			Count(Case().when(ticket.status_category == "Resolved", ticket.name).else_(None)).as_(
				"resolved"
			),
		)
		.where(period_cond(ticket, filters) & ticket.customer.isnotnull())
		.groupby(ticket.customer)
		.orderby(Count(ticket.name), order=Order.desc)
		.limit(200)
	)
	if has_org:
		query = query.select(customer.crm_organization.as_("organization")).groupby(
			customer.crm_organization
		)
	rows = query.run(as_dict=True)
	columns = [
		col("Member", "member", "Link", 200, "HD Customer"),
		col("Tickets", "tickets", "Int", 100),
		col("Open", "open", "Int", 90),
		col("Resolved", "resolved", "Int", 100),
	]
	if has_org:
		columns.insert(1, col("CRM Organization", "organization", "Link", 200, "CRM Organization"))
	chart = bar_chart(
		[r.member for r in rows if r.member],
		[r.tickets for r in rows],
		_("Tickets"),
	)
	return columns, rows, None, chart
