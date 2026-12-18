import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class MCXRetentionPolicy(Document):
	def validate(self):
		if cint(self.archive_after_days) < 1:
			frappe.throw(_("Enter an archive age of at least one day."))
