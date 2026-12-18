# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class MCXTicketApproval(Document):
	def onload(self):
		role = frappe.db.get_single_value("MCX Lifecycle Settings", "approver_role") or "Agent Manager"
		can_decide = bool(
			self.status == "Pending" and self.requested_by != frappe.session.user
			and {role, "System Manager"}.intersection(frappe.get_roles())
		)
		if can_decide and not frappe.has_permission("HD Ticket", "write", doc=self.ticket):
			can_decide = False
		self.set_onload("can_decide", can_decide)

	def validate(self):
		if not self.flags.get("mcx_approval_api"):
			frappe.throw(_("Approval records can only be changed through the lifecycle approval actions."), frappe.PermissionError)
		if self.is_new():
			if self.status != "Pending":
				frappe.throw(_("New approval requests must start in Pending state."))
			return
		previous = self.get_doc_before_save()
		if not previous:
			frappe.throw(_("Approval history could not be verified."), frappe.PermissionError)
		for field in ("ticket", "action", "target_status", "target_user", "source_status", "reason", "requested_by", "requested_on"):
			if self.get(field) != previous.get(field):
				frappe.throw(_("Approval request details are immutable."), frappe.PermissionError)
		if previous.status != "Pending" or self.status not in {"Approved", "Rejected", "Stale"}:
			frappe.throw(_("Only a pending approval can receive one final decision."), frappe.PermissionError)

	def on_trash(self):
		frappe.throw(_("Approval records are immutable and cannot be deleted."), frappe.PermissionError)
