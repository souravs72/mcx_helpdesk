# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class MCXIntakeEvent(Document):
	def autoname(self):
		self.name = self.event_key
