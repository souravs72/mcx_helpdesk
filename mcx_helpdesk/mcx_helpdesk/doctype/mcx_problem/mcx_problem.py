# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document


class MCXProblem(Document):
	def validate(self):
		seen: set[str] = set()
		for row in self.linked_incidents:
			if row.incident in seen:
				frappe.throw(_("An incident can only be linked once."))
			seen.add(row.incident)
			if not frappe.db.exists("HD Ticket", row.incident):
				frappe.throw(_("Linked incident {0} does not exist.").format(row.incident))
			if not frappe.has_permission("HD Ticket", "read", row.incident):
				frappe.throw(_("You do not have permission to link incident {0}.").format(row.incident), frappe.PermissionError)
			if frappe.db.get_value("HD Ticket", row.incident, "mcx_work_record_type") == "Service Request":
				frappe.throw(_("Only incident tickets can be linked to a problem."))
		if not self.linked_incidents:
			frappe.throw(_("Link at least one incident to this problem."))
		if self.status in {"Resolved", "Closed"} and not (self.root_cause or "").strip():
			frappe.throw(_("Record the root cause before resolving or closing a problem."))
		if self.status == "Known Error" and not (self.workaround or "").strip():
			frappe.throw(_("Record a workaround before marking a problem as a known error."))
