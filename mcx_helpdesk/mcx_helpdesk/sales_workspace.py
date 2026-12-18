# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Narrow sales access to owned Members' ticket summaries and auditable notes."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.query_builder import Order

TICKET_FIELDS = ("name", "subject", "status", "priority", "modified")
MAX_TICKETS = 50
MAX_NOTES = 100


def list_my_members() -> list[dict]:
    _require_sales_user()
    Customer = frappe.qb.DocType("HD Customer")
    return (
        frappe.qb.from_(Customer)
        .select(Customer.name, Customer.customer_name, Customer.mcx_sales_owner)
        .where(Customer.mcx_sales_owner == frappe.session.user)
        .orderby(Customer.customer_name, order=Order.asc)
        .limit(500)
        .run(as_dict=True)
    )


def get_member_tickets(customer: str) -> dict:
    _require_sales_owner(customer)
    Ticket = frappe.qb.DocType("HD Ticket")
    query = (
        frappe.qb.from_(Ticket)
        .select(*(getattr(Ticket, field) for field in TICKET_FIELDS))
        .where(Ticket.customer == customer)
    )
    if frappe.db.has_column("HD Ticket", "parent_ticket"):
        query = query.where((Ticket.parent_ticket.isnull()) | (Ticket.parent_ticket == ""))
    rows = query.orderby(Ticket.modified, order=Order.desc).limit(MAX_TICKETS + 1).run(as_dict=True)
    return {
        "customer": customer,
        "tickets": rows[:MAX_TICKETS],
        "truncated": len(rows) > MAX_TICKETS,
    }


def convert_lead_to_member(lead_name: str) -> dict:
    """Create or reuse one Helpdesk Member from an authorized CRM Lead."""
    _require_sales_user()
    if "crm" not in frappe.get_installed_apps():
        frappe.throw(_("CRM must be installed to convert a prospect."), frappe.ValidationError)
    if not isinstance(lead_name, str) or not lead_name.strip() or len(lead_name) > 140:
        frappe.throw(_("Choose a valid CRM Lead."), frappe.ValidationError)

    Lead = frappe.qb.DocType("CRM Lead")
    frappe.qb.from_(Lead).select(Lead.name).where(Lead.name == lead_name).for_update().run()
    lead = frappe.get_doc("CRM Lead", lead_name)
    frappe.has_permission("CRM Lead", "write", doc=lead, throw=True)
    if frappe.db.get_value("CRM Lead Status", lead.status, "type") == "Lost":
        frappe.throw(_("A Lost lead cannot be converted into a Helpdesk Member."), frappe.ValidationError)

    conversion = frappe.db.get_value(
        "MCX Sales Conversion", {"source_lead": lead.name}, ["customer", "contact"], as_dict=True
    )
    if conversion:
        return {
            "lead": lead.name,
            "customer": conversion.customer,
            "contact": conversion.contact,
            "created": False,
        }

    contact_name = lead.create_contact(throw=False)
    organization = lead.create_organization()
    if organization:
        Organization = frappe.qb.DocType("CRM Organization")
        frappe.qb.from_(Organization).select(Organization.name).where(
            Organization.name == organization
        ).for_update().run()
        member_name = frappe.db.get_value("HD Customer", {"mcx_crm_organization": organization}, "name")
    else:
        member_name = None

    owner = lead.lead_owner or frappe.session.user
    if member_name:
        member = frappe.get_doc("HD Customer", member_name)
        if member.get("mcx_sales_owner") and member.mcx_sales_owner != owner:
            frappe.throw(
                _("This Organization is already assigned to a different Sales Owner."),
                frappe.PermissionError,
            )
        if not member.get("mcx_sales_owner"):
            member.mcx_sales_owner = owner
        created = False
    else:
        customer_name = lead.organization or lead.lead_name or lead.name
        if not organization and frappe.db.exists("HD Customer", customer_name):
            customer_name = f"{customer_name[:90].rstrip()} ({lead.name})"
        if frappe.db.exists("HD Customer", customer_name):
            frappe.throw(
                _(
                    "A Helpdesk Member named {0} already exists. Link the matching Member before converting this Lead."
                ).format(customer_name),
                frappe.ValidationError,
            )
        member = frappe.new_doc("HD Customer")
        member.update(
            {
                "customer_name": customer_name,
                "customer_type": "Company" if organization else "Individual",
                "domain": _domain_from_website(lead.website),
                "mcx_sales_owner": owner,
                "mcx_source_crm_lead": lead.name,
                "mcx_crm_organization": organization,
                "primary_contact": contact_name,
            }
        )
        created = True

    if contact_name and not any(row.contact_name == contact_name for row in member.contacts):
        member.append("contacts", {"contact_name": contact_name})
    if contact_name and not member.primary_contact:
        member.primary_contact = contact_name
    if not member.get("mcx_source_crm_lead"):
        member.mcx_source_crm_lead = lead.name
    if not member.get("mcx_crm_organization") and organization:
        member.mcx_crm_organization = organization
    if member.is_new():
        member.insert(ignore_permissions=True)
    else:
        member.save(ignore_permissions=True)
    frappe.get_doc(
        {
            "doctype": "MCX Sales Conversion",
            "source_lead": lead.name,
            "customer": member.name,
            "contact": contact_name,
            "sales_owner": owner,
        }
    ).insert(ignore_permissions=True)
    return {"lead": lead.name, "customer": member.name, "contact": contact_name, "created": created}


def list_ticket_notes(ticket: str) -> list[dict]:
    require_sales_owner_ticket(ticket)
    return frappe.get_all(
        "MCX Sales Ticket Note",
        filters={"ticket": ticket, "sales_owner": frappe.session.user},
        fields=["name", "content", "creation", "sales_owner"],
        order_by="creation asc",
        limit=MAX_NOTES,
    )


def require_sales_owner_ticket(ticket_name: str) -> frappe._dict:
    _require_sales_user()
    if not isinstance(ticket_name, str) or not ticket_name.strip() or len(ticket_name) > 140:
        frappe.throw(_("Choose a valid ticket."), frappe.ValidationError)
    ticket = frappe.db.get_value(
        "HD Ticket", ticket_name, ["name", "customer", "status_category", "parent_ticket"], as_dict=True
    )
    if not ticket or ticket.parent_ticket or not ticket.customer:
        frappe.throw(_("Ticket is not available to this Sales User."), frappe.PermissionError)
    _require_sales_owner(ticket.customer)
    return ticket


def validate_customer_sales_owner(doc, method=None) -> None:
    if doc.doctype != "HD Customer" or not doc.get("mcx_sales_owner"):
        return
    previous = doc.get_doc_before_save()
    if not previous or previous.mcx_sales_owner != doc.mcx_sales_owner:
        user = frappe.db.get_value("User", doc.mcx_sales_owner, ["enabled", "user_type"], as_dict=True)
        if not user or not user.enabled or user.user_type != "System User":
            frappe.throw(_("Sales Owner must be an enabled System User."), frappe.ValidationError)
    if "crm" in frappe.get_installed_apps():
        if doc.get("mcx_crm_organization") and not frappe.db.exists(
            "CRM Organization", doc.mcx_crm_organization
        ):
            frappe.throw(_("Select an existing CRM Organization."), frappe.ValidationError)
        if doc.get("mcx_source_crm_lead") and not frappe.db.exists("CRM Lead", doc.mcx_source_crm_lead):
            frappe.throw(_("Select an existing CRM Lead."), frappe.ValidationError)


def note_has_permission(doc, ptype: str | None = None, user: str | None = None, **kwargs) -> bool:
    user = user or frappe.session.user
    if ptype not in {None, "read", "create"}:
        return False
    if _is_agent(user):
        return ptype == "read" and bool(frappe.has_permission("HD Ticket", "read", doc=doc.ticket, user=user))
    if ptype == "create" and doc.is_new():
        return _is_sales_user(user) and _is_ticket_owned_by(ticket=doc.ticket, owner=user)
    if ptype == "create":
        return False
    if not _is_sales_user(user) or doc.sales_owner != user:
        return False
    customer = frappe.db.get_value("HD Ticket", doc.ticket, "customer")
    return bool(customer and frappe.db.get_value("HD Customer", customer, "mcx_sales_owner") == user)


def _is_ticket_owned_by(ticket: str, owner: str) -> bool:
    customer = frappe.db.get_value("HD Ticket", ticket, "customer")
    return bool(
        customer and frappe.db.get_value("HD Customer", {"name": customer, "mcx_sales_owner": owner}, "name")
    )


def note_query_conditions(user: str | None = None) -> str:
    user = user or frappe.session.user
    if _is_agent(user):
        return ""
    if not _is_sales_user(user):
        return "1=0"
    return f"`tabMCX Sales Ticket Note`.sales_owner = {frappe.db.escape(user)}"


def conversion_has_permission(doc, ptype: str | None = None, user: str | None = None, **kwargs) -> bool:
	user = user or frappe.session.user
	if ptype == "report":
		return _is_agent(user) or _is_sales_user(user)
	if ptype not in {None, "read"}:
		return False
	if _is_agent(user):
		return ptype == "read"
	return ptype == "read" and _is_sales_user(user) and doc.sales_owner == user


def conversion_query_conditions(user: str | None = None) -> str:
    user = user or frappe.session.user
    if _is_agent(user):
        return ""
    if not _is_sales_user(user):
        return "1=0"
    return f"`tabMCX Sales Conversion`.sales_owner = {frappe.db.escape(user)}"


def _require_sales_owner(customer: str) -> None:
    _require_sales_user()
    if not isinstance(customer, str) or not customer.strip() or len(customer) > 140:
        frappe.throw(_("Choose a valid Member."), frappe.ValidationError)
    owner = frappe.db.get_value("HD Customer", customer, "mcx_sales_owner")
    if owner != frappe.session.user:
        frappe.throw(_("This Member is not assigned to your sales account."), frappe.PermissionError)


def _require_sales_user() -> None:
    if not _is_sales_user():
        frappe.throw(_("Only CRM Sales Users can use the sales workspace."), frappe.PermissionError)


def _is_sales_user(user: str | None = None) -> bool:
    user = user or frappe.session.user
    return bool({"Sales User", "Sales Manager"} & set(frappe.get_roles(user)))


def _is_agent(user: str | None = None) -> bool:
    try:
        from helpdesk.utils import is_agent

        return bool(is_agent(user))
    except ImportError:
        return False


def _domain_from_website(website: str | None) -> str | None:
    if not website:
        return None
    from urllib.parse import urlparse

    return urlparse(website if "://" in website else f"https://{website}").hostname
