"""Optional CRM role permissions for the restricted sales workspace records."""

from __future__ import annotations

import frappe


def ensure_sales_note_permissions() -> None:
    """Grant narrowly scoped permissions to CRM sales roles when installed."""
    if "crm" not in frappe.get_installed_apps():
        return
    doctype_permissions = {
        "MCX Sales Ticket Note": {"read": 1, "select": 1, "create": 1},
		"MCX Sales Conversion": {"read": 1, "select": 1, "create": 0, "report": 1},
		"MCX Daily Agenda": {"read": 1, "select": 1, "create": 0, "write": 1, "report": 1},
    }
    for doctype, permissions in doctype_permissions.items():
        if not frappe.db.exists("DocType", doctype):
            continue
        for role in ("Sales User", "Sales Manager"):
            if not frappe.db.exists("Role", role):
                continue
            name = frappe.db.get_value(
                "Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}, "name"
            )
            if name:
                frappe.db.set_value("Custom DocPerm", name, permissions, update_modified=False)
                continue
            frappe.get_doc(
                {
                    "doctype": "Custom DocPerm",
                    "parent": doctype,
                    "parenttype": "DocType",
                    "parentfield": "permissions",
                    "role": role,
                    "permlevel": 0,
                    **permissions,
                }
            ).insert(ignore_permissions=True)
