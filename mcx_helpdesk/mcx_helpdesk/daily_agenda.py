# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Build bounded daily sales agendas from permission-checked source records."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder.functions import Count
from pypika import Case
from frappe.utils import add_to_date, getdate

TICKET_LIMIT = 100
TASK_LIMIT = 100
EVENT_LIMIT = 100
UPCOMING_DAYS = 7


def open_daily_agenda(agenda_date: str) -> dict:
    """Create or refresh today's agenda for the signed-in sales owner."""
    user = frappe.session.user
    _require_sales_user(user)
    if not isinstance(agenda_date, str) or not agenda_date.strip():
        frappe.throw(_("Choose an agenda date."), frappe.ValidationError)
    try:
        day = getdate(agenda_date)
    except (TypeError, ValueError):
        frappe.throw(_("Enter a valid agenda date."), frappe.ValidationError)

    key = f"{user}-{day.isoformat()}"
    name = frappe.db.get_value("MCX Daily Agenda", {"agenda_key": key}, "name")
    if name:
        agenda = frappe.get_doc("MCX Daily Agenda", name, for_update=True)
        agenda.check_permission("write")
    else:
        agenda = frappe.get_doc(
            {
                "doctype": "MCX Daily Agenda",
                "agenda_key": key,
                "agenda_date": day,
                "sales_owner": user,
            }
        )
        agenda.flags.ignore_permissions = True

    _refresh_items(agenda, day)
    if agenda.is_new():
        savepoint = "mcx_daily_agenda_insert"
        frappe.db.savepoint(savepoint)
        try:
            agenda.insert(ignore_permissions=True)
        except frappe.DuplicateEntryError:
            frappe.db.rollback(save_point=savepoint)
            name = frappe.db.get_value("MCX Daily Agenda", {"agenda_key": key}, "name")
            if not name:
                raise
            agenda = frappe.get_doc("MCX Daily Agenda", name, for_update=True)
            agenda.check_permission("write")
            _refresh_items(agenda, day)
            agenda.save(ignore_permissions=True)
    else:
        agenda.save(ignore_permissions=True)
    return _agenda_payload(agenda)


def update_agenda_outcome(agenda_name: str, item_name: str, outcome: str, note: str = "") -> dict:
    _require_sales_user()
    if not all(isinstance(value, str) for value in (agenda_name, item_name, outcome, note)):
        frappe.throw(_("Agenda outcome fields must be text."), frappe.ValidationError)
    if outcome not in {"Done", "Deferred", "Follow-up Required"}:
        frappe.throw(_("Choose Done, Deferred, or Follow-up Required."), frappe.ValidationError)
    if len(note.strip()) > 1000:
        frappe.throw(_("Outcome notes must be at most 1000 characters."), frappe.ValidationError)

    agenda = frappe.get_doc("MCX Daily Agenda", agenda_name, for_update=True)
    agenda.check_permission("write")
    item = next((row for row in agenda.items if row.name == item_name), None)
    if not item:
        frappe.throw(_("Agenda item does not belong to this agenda."), frappe.PermissionError)
    item.outcome = outcome
    item.outcome_note = note.strip()
    agenda.save()
    return {
        "name": item.name,
        "outcome": item.outcome,
        "outcome_note": item.outcome_note,
        "outcome_by": item.outcome_by,
        "outcome_at": item.outcome_at,
    }


def get_team_agenda_summary(agenda_date: str) -> list[dict]:
    if not _is_supervisor():
        frappe.throw(_("Sales Manager or Agent Manager role required."), frappe.PermissionError)
    if not isinstance(agenda_date, str) or not agenda_date.strip():
        frappe.throw(_("Choose an agenda date."), frappe.ValidationError)
    try:
        day = getdate(agenda_date)
    except (TypeError, ValueError):
        frappe.throw(_("Enter a valid agenda date."), frappe.ValidationError)

    agenda = frappe.qb.DocType("MCX Daily Agenda")
    item = frappe.qb.DocType("MCX Daily Agenda Item")
    return (
        frappe.qb.from_(agenda)
        .left_join(item)
        .on((item.parent == agenda.name) & (item.parenttype == "MCX Daily Agenda"))
        .select(
            agenda.sales_owner,
            Count(item.name).as_("total"),
            Count(Case().when(item.outcome == "Done", item.name).else_(None)).as_("done"),
            Count(Case().when(item.outcome == "Deferred", item.name).else_(None)).as_("deferred"),
            Count(
                Case().when(item.outcome == "Follow-up Required", item.name).else_(None)
            ).as_("follow_up_required"),
            Count(Case().when(item.outcome == "Pending", item.name).else_(None)).as_("pending"),
        )
        .where(agenda.agenda_date == day)
        .groupby(agenda.sales_owner)
        .orderby(agenda.sales_owner, order=Order.asc)
        .limit(500)
        .run(as_dict=True)
    )


def agenda_has_permission(doc, ptype: str | None = None, user: str | None = None, **kwargs) -> bool:
	user = user or frappe.session.user
	if ptype == "report":
		return _is_agent_manager(user) or _has_role(user, "Sales Manager")
	if ptype not in {None, "read", "select", "write"}:
		return False
	if _is_agent_manager(user):
		return ptype in {"read", "select"}
	if _has_role(user, "Sales Manager") and ptype in {"read", "select"}:
		return True
	if not _has_sales_role(user) or doc.sales_owner != user:
		return False
	return ptype in {"read", "select", "write"}


def agenda_query_conditions(user: str | None = None) -> str:
    user = user or frappe.session.user
    if _is_agent_manager(user) or _has_role(user, "Sales Manager"):
        return ""
    if not _has_sales_role(user):
        return "1=0"
    return f"`tabMCX Daily Agenda`.sales_owner = {frappe.db.escape(user)}"


def _refresh_items(agenda, day) -> None:
    previous = {(row.source_doctype, row.source_name): row.as_dict() for row in agenda.items}
    candidates = _collect_candidates(agenda.sales_owner, day)
    seen = set()
    agenda.flags.mcx_agenda_refresh = True
    agenda.set("items", [])
    for candidate in candidates:
        key = (candidate["source_doctype"], candidate["source_name"])
        seen.add(key)
        old = previous.get(key)
        if old:
            candidate.update(
                {
                    "outcome": old.get("outcome") or "Pending",
                    "outcome_note": old.get("outcome_note"),
                    "outcome_by": old.get("outcome_by"),
                    "outcome_at": old.get("outcome_at"),
                }
            )
        candidate["is_active"] = 1
        agenda.append("items", candidate)

    for key, old in previous.items():
        if key not in seen and old.get("outcome") not in (None, "", "Pending"):
            old["is_active"] = 0
            agenda.append("items", old)

    agenda.items.sort(
        key=lambda row: (row.due_at is None, str(row.due_at or ""), row.source_doctype, row.source_name)
    )


def _collect_candidates(user: str, day) -> list[dict]:
    end = add_to_date(day, days=UPCOMING_DAYS, as_datetime=True)
    items = _ticket_candidates(user, end)
    items.extend(_task_candidates(user, end))
    items.extend(_event_candidates(user, day, end))
    return items


def _ticket_candidates(user: str, horizon) -> list[dict]:
    Customer = frappe.qb.DocType("HD Customer")
    Ticket = frappe.qb.DocType("HD Ticket")
    query = (
        frappe.qb.from_(Ticket)
        .join(Customer)
        .on(Ticket.customer == Customer.name)
        .select(
            Ticket.name,
            Ticket.subject,
            Ticket.priority,
            Ticket.response_by,
            Ticket.resolution_by,
            Ticket.mcx_sla_risk_level,
            Ticket.mcx_sla_risk_target,
        )
        .where(Customer.mcx_sales_owner == user)
        .where((Ticket.status_category.isnull()) | (Ticket.status_category != "Resolved"))
        .where(
            (Ticket.mcx_sla_risk_level.isin(["Warning", "Critical"]))
            | (Ticket.response_by <= horizon)
            | (Ticket.resolution_by <= horizon)
        )
    )
    if frappe.db.has_column("HD Ticket", "parent_ticket"):
        query = query.where((Ticket.parent_ticket.isnull()) | (Ticket.parent_ticket == ""))
    rows = query.orderby(Ticket.response_by, order=Order.asc).limit(TICKET_LIMIT).run(as_dict=True)
    items = []
    for row in rows:
        target = row.mcx_sla_risk_target
        due = row.response_by if target == "First Response" else row.resolution_by
        risk = row.mcx_sla_risk_level
        if risk in (None, "", "None"):
            risk = _("SLA due")
        priority = {"Urgent": "Critical", "High": "High", "Medium": "Medium", "Low": "Low"}.get(
            row.priority, "Medium"
        )
        items.append(
            {
                "source_doctype": "HD Ticket",
                "source_name": row.name,
                "title": f"{risk}: {(row.subject or row.name)[:120]}",
                "due_at": due,
                "priority": priority,
                "outcome": "Pending",
                "is_active": 1,
            }
        )
    return items


def _task_candidates(user: str, horizon) -> list[dict]:
    if "crm" not in frappe.get_installed_apps():
        return []
    rows = frappe.get_list(
        "CRM Task",
        filters={
            "assigned_to": user,
            "status": ["not in", ["Done", "Canceled"]],
            "due_date": ["<=", horizon],
        },
        fields=["name", "title", "priority", "due_date"],
        order_by="due_date asc",
        limit_page_length=TASK_LIMIT,
    )
    return [
        {
            "source_doctype": "CRM Task",
            "source_name": row.name,
            "title": row.title[:140],
            "due_at": row.due_date,
            "priority": row.priority if row.priority in {"Low", "Medium", "High"} else "Medium",
            "outcome": "Pending",
            "is_active": 1,
        }
        for row in rows
    ]


def _event_candidates(user: str, day, horizon) -> list[dict]:
    participant_filters = {
        "parenttype": "Event",
        "reference_doctype": "User",
        "reference_docname": user,
    }
    names = set(
        frappe.get_all("Event Participants", filters=participant_filters, pluck="parent", limit=EVENT_LIMIT)
    )
    names.update(
        frappe.get_all(
            "Event Participants",
            filters={"parenttype": "Event", "email": user},
            pluck="parent",
            limit=EVENT_LIMIT,
        )
    )
    owned = frappe.get_list(
        "Event",
        filters={"owner": user, "starts_on": ["between", [day, horizon]], "status": "Open"},
        pluck="name",
        limit_page_length=EVENT_LIMIT,
    )
    names.update(owned)
    if not names:
        return []
    rows = frappe.get_list(
        "Event",
        filters={"name": ["in", sorted(names)], "starts_on": ["between", [day, horizon]], "status": "Open"},
        fields=["name", "subject", "starts_on"],
        order_by="starts_on asc",
        limit_page_length=EVENT_LIMIT,
    )
    return [
        {
            "source_doctype": "Event",
            "source_name": row.name,
            "title": row.subject[:140],
            "due_at": row.starts_on,
            "priority": "Low",
            "outcome": "Pending",
            "is_active": 1,
        }
        for row in rows
    ]


def _agenda_payload(agenda) -> dict:
    return {
        "name": agenda.name,
        "agenda_date": agenda.agenda_date,
        "sales_owner": agenda.sales_owner,
        "items": [row.as_dict() for row in agenda.items],
    }


def _require_sales_user(user: str | None = None) -> None:
    if not _has_sales_role(user or frappe.session.user):
        frappe.throw(_("Only CRM Sales Users can use the daily agenda."), frappe.PermissionError)


def _is_supervisor() -> bool:
    user = frappe.session.user
    return _has_role(user, "Sales Manager") or _is_agent_manager(user)


def _has_sales_role(user: str) -> bool:
    return _has_role(user, "Sales User") or _has_role(user, "Sales Manager")


def _is_agent_manager(user: str) -> bool:
    return user == "Administrator" or _has_role(user, "System Manager") or _has_role(user, "Agent Manager")


def _has_role(user: str, role: str) -> bool:
    return role in frappe.get_roles(user)
