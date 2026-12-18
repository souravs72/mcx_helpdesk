# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document


class MCXSalesConversion(Document):
    def validate(self):
        if "crm" not in frappe.get_installed_apps() or not frappe.db.exists("CRM Lead", self.source_lead):
            frappe.throw(_("Select an existing CRM Lead."), frappe.ValidationError)
        if not frappe.db.get_value(
            "HD Customer", {"name": self.customer, "mcx_sales_owner": self.sales_owner}, "name"
        ):
            frappe.throw(_("Conversion owner must match the Member's Sales Owner."), frappe.ValidationError)
        if not self.is_new() and any(
            self.has_value_changed(field) for field in ("source_lead", "customer", "contact", "sales_owner")
        ):
            frappe.throw(_("Sales conversion history is immutable."), frappe.PermissionError)
