from __future__ import annotations

import frappe
from frappe import _

from mcx_helpdesk.mcx_helpdesk.daily_agenda import get_team_agenda_summary


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not isinstance(filters.get("agenda_date"), str) or not filters.agenda_date:
		frappe.throw(_("Choose an Agenda Date."), frappe.ValidationError)

	rows = get_team_agenda_summary(filters.agenda_date)
	columns = [
		{"label": _("Sales Owner"), "fieldname": "sales_owner", "fieldtype": "Link", "options": "User", "width": 220},
		{"label": _("Planned"), "fieldname": "total", "fieldtype": "Int", "width": 100},
		{"label": _("Done"), "fieldname": "done", "fieldtype": "Int", "width": 100},
		{"label": _("Deferred"), "fieldname": "deferred", "fieldtype": "Int", "width": 100},
		{"label": _("Follow-up Required"), "fieldname": "follow_up_required", "fieldtype": "Int", "width": 150},
		{"label": _("Pending"), "fieldname": "pending", "fieldtype": "Int", "width": 100},
	]
	if not rows:
		return columns, [], _("No agenda records were found for this date."), None
	return columns, rows, None, None
