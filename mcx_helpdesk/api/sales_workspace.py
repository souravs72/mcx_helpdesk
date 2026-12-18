# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Role-restricted sales workspace actions."""

from __future__ import annotations

import frappe
from frappe import _

from mcx_helpdesk.mcx_helpdesk.sales_workspace import (
    convert_lead_to_member as _convert_lead_to_member,
    get_member_tickets as _get_member_tickets,
    list_my_members as _list_my_members,
    list_ticket_notes as _list_ticket_notes,
)
from mcx_helpdesk.mcx_helpdesk.daily_agenda import (
    get_team_agenda_summary as _get_team_agenda_summary,
    open_daily_agenda as _open_daily_agenda,
    update_agenda_outcome as _update_agenda_outcome,
)


@frappe.whitelist(methods=["GET"])
def list_my_members() -> list[dict]:
    return _list_my_members()


@frappe.whitelist(methods=["GET"])
def get_member_tickets(customer: str) -> dict:
    return _get_member_tickets(customer)


@frappe.whitelist(methods=["POST"])
def convert_lead_to_member(lead: str) -> dict:
    return _convert_lead_to_member(lead)


@frappe.whitelist(methods=["GET"])
def list_ticket_notes(ticket: str) -> list[dict]:
    return _list_ticket_notes(ticket)


@frappe.whitelist(methods=["POST"])
def add_ticket_note(ticket: str, content: str) -> dict:
    if not isinstance(content, str) or not content.strip() or len(content.strip()) > 2000:
        frappe.throw(_("Note must contain 1 to 2000 characters."), frappe.ValidationError)
    doc = frappe.get_doc(
        {"doctype": "MCX Sales Ticket Note", "ticket": ticket, "content": content.strip()}
    ).insert()
    return {"name": doc.name, "ticket": doc.ticket, "creation": doc.creation}


@frappe.whitelist(methods=["POST"])
def open_daily_agenda(agenda_date: str) -> dict:
    return _open_daily_agenda(agenda_date)


@frappe.whitelist(methods=["POST"])
def update_agenda_outcome(agenda: str, item: str, outcome: str, note: str = "") -> dict:
    return _update_agenda_outcome(agenda, item, outcome, note)


@frappe.whitelist(methods=["GET"])
def get_team_agenda_summary(agenda_date: str) -> list[dict]:
    return _get_team_agenda_summary(agenda_date)
