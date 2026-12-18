import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class MCXReportingEvidence(Document):
	def validate(self):
		if cint(self.success_count) > cint(self.sample_count):
			frappe.throw(_("Successful outcomes cannot exceed the sample count."), frappe.ValidationError)
