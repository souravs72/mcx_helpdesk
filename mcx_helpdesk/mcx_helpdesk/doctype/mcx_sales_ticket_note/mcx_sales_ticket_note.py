# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document


class MCXSalesTicketNote(Document):
    def before_insert(self):
        from mcx_helpdesk.mcx_helpdesk.sales_workspace import require_sales_owner_ticket

        ticket = require_sales_owner_ticket(self.ticket)
        self.sales_owner = frappe.session.user
        if ticket.status_category == "Resolved":
            frappe.throw(_("Sales notes can only be added to open tickets."), frappe.PermissionError)

    def validate(self):
        content = (self.content or "").strip()
        if not content or len(content) > 2000:
            frappe.throw(_("Note must contain 1 to 2000 characters."), frappe.ValidationError)
        self.content = content
        if not self.is_new() and self.has_value_changed("content"):
            frappe.throw(_("Sales ticket notes are immutable."), frappe.PermissionError)
        if not self.is_new() and self.has_value_changed("sales_owner"):
            frappe.throw(_("The sales owner cannot be changed after creation."), frappe.PermissionError)
