# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Link HD Customer to CRM Organization and list that member's tickets for sales."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.query_builder import Order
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
	tickets = _query_member_tickets(customer, show_resolved)
	return {
		"customer": customer,
		"tickets": tickets,
		"can_open": is_agent(),
		"truncated": len(tickets) >= TICKET_LIST_LIMIT,
	}


def _customer_for_organization(organization: str) -> str | None:
	if not _has_org_column():
		return None
	return frappe.db.get_value("HD Customer", {"crm_organization": organization}, "name")


def _query_member_tickets(customer: str, show_resolved: bool) -> list[dict]:
	Ticket = frappe.qb.DocType("HD Ticket")
	query = (
		frappe.qb.from_(Ticket)
		.select(
			Ticket.name,
			Ticket.subject,
			Ticket.status,
			Ticket.status_category,
			Ticket.priority,
			Ticket.agent_group,
			Ticket.modified,
		)
		.where(Ticket.customer == customer)
	)
	if frappe.db.has_column("HD Ticket", "parent_ticket"):
		query = query.where(
			(Ticket.parent_ticket.isnull()) | (Ticket.parent_ticket == "")
		)
	if not show_resolved:
		query = query.where(
			(Ticket.status_category.isnull())
			| (Ticket.status_category == "")
			| (Ticket.status_category != "Resolved")
		)
	rows = query.orderby(Ticket.modified, order=Order.desc).limit(TICKET_LIST_LIMIT).run(
		as_dict=True
	)
	return [{field: row.get(field) for field in TICKET_LIST_FIELDS} for row in rows]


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
