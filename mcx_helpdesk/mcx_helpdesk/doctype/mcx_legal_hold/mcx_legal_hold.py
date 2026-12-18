import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from mcx_helpdesk.mcx_helpdesk.governance import lock_ticket


class MCXLegalHold(Document):
	def validate(self):
		previous = self.get_doc_before_save()
		if previous and (previous.ticket != self.ticket or previous.reason != self.reason or not previous.active):
			frappe.throw(_("Hold history is immutable. Create a new hold when needed."))
		lock_ticket(self.ticket)
		if self.is_new() and not self.active:
			frappe.throw(_("A new hold must be active."))
		if previous and not self.active:
			if not (self.release_reason or "").strip():
				frappe.throw(_("Enter a release reason."))
			self.released_by = frappe.session.user
			self.released_on = now_datetime()
		else:
			self.released_by = None
			self.released_on = None
			self.release_reason = None

	def on_trash(self):
		frappe.throw(_("Legal hold history cannot be deleted."), frappe.PermissionError)
