import frappe
from frappe import _
from frappe.model.document import Document


class MCXTicketArchive(Document):
	def validate(self):
		if not self.is_new() or not self.flags.mcx_archive_job:
			frappe.throw(_("Only the retention job may create archive snapshots."), frappe.PermissionError)

	def on_trash(self):
		frappe.throw(_("Archive snapshots cannot be deleted from Desk."), frappe.PermissionError)
