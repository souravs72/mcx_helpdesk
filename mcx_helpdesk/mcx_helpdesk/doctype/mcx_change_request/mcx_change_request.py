# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document


class MCXChangeRequest(Document):
	def validate(self):
		previous = self.get_doc_before_save()
		if self.status in {"Pending Approval", "Approved", "Rejected", "Implemented", "Cancelled"} and not self.flags.get("mcx_change_api"):
			frappe.throw(_("Change status can only be updated through the change actions."), frappe.PermissionError)
		if previous and previous.status == "Pending Approval" and not self.flags.get("mcx_change_api"):
			frappe.throw(_("A pending change request cannot be edited."), frappe.PermissionError)
		if previous and previous.status in {"Approved", "Rejected", "Implemented", "Cancelled"} and not self.flags.get("mcx_change_api"):
			frappe.throw(_("A decided change request cannot be edited."), frappe.PermissionError)
		seen: set[str] = set()
		for row in self.affected_tickets:
			if row.ticket in seen:
				frappe.throw(_("An affected ticket can only be linked once."))
			seen.add(row.ticket)
			if not frappe.db.exists("HD Ticket", row.ticket):
				frappe.throw(_("Affected ticket {0} does not exist.").format(row.ticket))
			if not frappe.has_permission("HD Ticket", "read", row.ticket):
				frappe.throw(_("You do not have permission to link ticket {0}.").format(row.ticket), frappe.PermissionError)
		if self.affected_problem and not frappe.has_permission("MCX Problem", "read", self.affected_problem):
			frappe.throw(_("You do not have permission to link this problem."), frappe.PermissionError)
