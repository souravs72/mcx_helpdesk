# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class MCXEscalationSettings(Document):
	def validate(self):
		interval_value = self.get("reescalate_after_business_hours")
		if interval_value is None or interval_value == "" or (
			interval_value == 0 and not self.is_new() and not self.has_value_changed("reescalate_after_business_hours")
		):
			interval_value = self.get("reescalate_after_hours")
		interval = 4 if interval_value is None or interval_value == "" else flt(interval_value)
		if interval <= 0 or interval > 168:
			frappe.throw(_("Re-escalation interval must be greater than zero and at most 168 business hours."))

		for field in ("l4_user", "l5_user"):
			user = self.get(field)
			if not user:
				continue
			if not frappe.db.exists("User", {"name": user, "enabled": 1}):
				frappe.throw(_("{0} must be an enabled User.").format(_(self.meta.get_label(field))))
			if not frappe.db.exists("HD Agent", {"user": user, "is_active": 1}):
				frappe.throw(_("{0} must have an active Helpdesk agent record.").format(_(self.meta.get_label(field))))
