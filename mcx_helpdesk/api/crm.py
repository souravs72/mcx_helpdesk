# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""CRM Organization ticket list for sales and agents."""

from __future__ import annotations

import frappe

from mcx_helpdesk.mcx_helpdesk.crm_link import list_organization_tickets


@frappe.whitelist(methods=["GET", "POST"])
def get_organization_tickets(organization: str, include_resolved: int = 0) -> dict:
	return list_organization_tickets(organization, include_resolved)
