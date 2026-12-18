# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Link HD Customer to CRM Organization and list that member's tickets for sales."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint
from helpdesk.utils import is_agent

TICKET_LIST_LIMIT = 50
TICKET_LIST_FIELDS = (
	"name",
	"subject",
	"status",
	"status_category",
	"priority",
	"agent_group",
	"modified",
)


def crm_installed() -> bool:
	return "crm" in frappe.get_installed_apps()


def validate_customer_organization(doc, method=None):
	"""One HD Customer per CRM Organization. Skip when CRM is not installed."""
	if doc.doctype != "HD Customer":
		return
	if not crm_installed() or not _has_org_column():
		return

	org = doc.get("crm_organization") or ""
	if not org:
		return
	if not isinstance(org, str):
		frappe.throw(_("CRM Organization must be an organization name."), frappe.ValidationError)
	if not frappe.db.exists("CRM Organization", org):
		frappe.throw(
			_("CRM Organization {0} does not exist.").format(org),
			frappe.ValidationError,
		)
	other = frappe.db.get_value(
		"HD Customer",
		{"crm_organization": org, "name": ["!=", doc.name]},
		"name",
	)
	if other:
		frappe.throw(
			_("CRM Organization {0} is already linked to {1}.").format(org, other),
			frappe.ValidationError,
		)


def list_organization_tickets(organization: str, include_resolved: int = 0) -> dict:
	"""Return parent tickets for the HD Customer linked to this organization."""
	if not isinstance(organization, str) or not organization.strip():
		frappe.throw(
			_("organization must be a non-empty string."),
			frappe.ValidationError,
		)
	_require_sales_or_agent()
	if not crm_installed():
		frappe.throw(_("CRM is not installed."), frappe.ValidationError)
	if not frappe.db.exists("CRM Organization", organization):
		frappe.throw(
			_("CRM Organization {0} does not exist.").format(organization),
			frappe.DoesNotExistError,
		)
	if not is_agent():
		frappe.has_permission("CRM Organization", doc=organization, ptype="read", throw=True)

	customer = _customer_for_organization(organization)
	if not customer:
		return {"customer": None, "tickets": [], "can_open": is_agent(), "truncated": False}

	show_resolved = bool(cint(include_resolved)) and is_agent()
	if not is_agent():
		from mcx_helpdesk.mcx_helpdesk.sales_workspace import get_member_tickets

		result = get_member_tickets(customer)
		result["can_open"] = False
		return result
	tickets = _query_member_tickets(customer, show_resolved)
	return {
		"customer": customer,
		"tickets": tickets,
		"can_open": is_agent(),
		"truncated": len(tickets) >= TICKET_LIST_LIMIT,
	}


def _customer_for_organization(organization: str) -> str | None:
	for fieldname in ("mcx_crm_organization", "crm_organization"):
		if frappe.db.has_column("HD Customer", fieldname):
			customer = frappe.db.get_value("HD Customer", {fieldname: organization}, "name")
			if customer:
				return customer
	return None


def _query_member_tickets(customer: str, show_resolved: bool) -> list[dict]:
	filters = {"customer": customer}
	if frappe.db.has_column("HD Ticket", "parent_ticket"):
		filters["parent_ticket"] = ["is", "not set"]
	if not show_resolved:
		filters["status_category"] = ["!=", "Resolved"]
	rows = frappe.get_list(
		"HD Ticket", filters=filters, fields=list(TICKET_LIST_FIELDS),
		order_by="modified desc", limit_page_length=TICKET_LIST_LIMIT,
	)
	# Native Helpdesk applies team visibility at document access as well as list access.
	return [row for row in rows if frappe.has_permission("HD Ticket", "read", doc=row.name)]


def _require_sales_or_agent() -> None:
	if is_agent() or _is_sales_user():
		return
	frappe.throw(
		_("Only agents and sales users can view organization tickets."),
		frappe.PermissionError,
	)


def _is_sales_user() -> bool:
	if not crm_installed():
		return False
	from crm.utils import is_sales_user

	return bool(is_sales_user())


def _has_org_column() -> bool:
	return bool(frappe.db.has_column("HD Customer", "crm_organization"))
