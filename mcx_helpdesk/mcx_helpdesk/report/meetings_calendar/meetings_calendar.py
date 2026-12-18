from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate

MAX_RANGE_DAYS = 366
MAX_ROWS = 500
MAX_TASKS = 5000
MEETING_ROLES = {"Sales User", "Sales Manager", "Agent", "Agent Manager", "System Manager"}


def execute(filters=None):
	if not MEETING_ROLES.intersection(frappe.get_roles()):
		frappe.throw(_("You do not have permission to view meetings."), frappe.PermissionError)
	filters = frappe._dict(filters or {})
	from_date = _date_filter(filters.get("from_date"), "From Date") or getdate(add_days(nowdate(), -30))
	to_date = _date_filter(filters.get("to_date"), "To Date") or getdate(add_days(nowdate(), 30))
	if to_date < from_date:
		frappe.throw(_("To Date cannot be before From Date."), frappe.ValidationError)
	if (to_date - from_date).days > MAX_RANGE_DAYS:
		frappe.throw(_("Date range cannot exceed {0} days.").format(MAX_RANGE_DAYS), frappe.ValidationError)

	rows = frappe.get_list(
		"Event",
		filters={
			"starts_on": ["between", [from_date, add_days(to_date, 1)]],
			"event_category": "Meeting",
		},
		fields=["name", "subject", "starts_on", "ends_on", "status", "owner"],
		order_by="starts_on asc",
		limit_page_length=MAX_ROWS + 1,
	)
	truncated = len(rows) > MAX_ROWS
	rows = rows[:MAX_ROWS]
	follow_ups = {}
	if rows and "crm" in frappe.get_installed_apps():
		tasks = frappe.get_list(
			"CRM Task",
			filters={
				"reference_doctype": "Event",
				"reference_docname": ["in", [row.name for row in rows]],
			},
			fields=["reference_docname", "status"],
			limit_page_length=MAX_TASKS + 1,
		)
		if len(tasks) > MAX_TASKS:
			frappe.throw(
				_("Follow-up volume exceeds the safe report limit. Narrow the meeting date range."),
				frappe.ValidationError,
			)
		for task in tasks:
			counts = follow_ups.setdefault(
				task.reference_docname, {"open": 0, "done": 0, "cancelled": 0}
			)
			state = {"Done": "done", "Canceled": "cancelled"}.get(task.status, "open")
			counts[state] += 1
	for row in rows:
		counts = follow_ups.get(row.name, {"open": 0, "done": 0, "cancelled": 0})
		row["follow_ups"] = _("{0} open / {1} done / {2} canceled").format(
			counts["open"], counts["done"], counts["cancelled"]
		)
	columns = [
		{"label": _("Meeting"), "fieldname": "name", "fieldtype": "Link", "options": "Event", "width": 120},
		{"label": _("Subject"), "fieldname": "subject", "fieldtype": "Data", "width": 300},
		{"label": _("Starts"), "fieldname": "starts_on", "fieldtype": "Datetime", "width": 170},
		{"label": _("Ends"), "fieldname": "ends_on", "fieldtype": "Datetime", "width": 170},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 120},
		{"label": _("Owner"), "fieldname": "owner", "fieldtype": "Link", "options": "User", "width": 220},
		{"label": _("Follow-up Tasks"), "fieldname": "follow_ups", "fieldtype": "Data", "width": 160},
	]
	message = _("Showing the first {0} permission-visible meetings.").format(MAX_ROWS) if truncated else None
	if not rows:
		message = _("No permission-visible meetings were found for this date range.")
	return columns, rows, message, None


def _date_filter(value, label):
	if value in (None, ""):
		return None
	if not isinstance(value, str):
		frappe.throw(_("{0} must be a date.").format(label), frappe.ValidationError)
	try:
		return getdate(value)
	except (TypeError, ValueError):
		frappe.throw(_("{0} must be a valid date.").format(label), frappe.ValidationError)
