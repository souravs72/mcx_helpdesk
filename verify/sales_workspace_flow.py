import sys

import frappe
from helpdesk.consts import DEFAULT_SLA
from frappe.utils import add_to_date, getdate, now_datetime
from frappe.desk.query_report import run as run_query_report

from mcx_helpdesk.api.sales_workspace import (
    add_ticket_note,
    convert_lead_to_member,
    get_member_tickets,
    get_team_agenda_summary,
    list_my_members,
    list_ticket_notes,
    open_daily_agenda,
    update_agenda_outcome,
)
from mcx_helpdesk.api.reports import get_mis_catalogue
from mcx_helpdesk.api.role_hub import get_role_hub
from mcx_helpdesk.setup.demo import setup_demo_site
from mcx_helpdesk.mcx_helpdesk.report.daily_agenda_and_eod_status.daily_agenda_and_eod_status import (
    execute as run_agenda_report,
)
from mcx_helpdesk.mcx_helpdesk.report.meetings_calendar.meetings_calendar import (
    execute as run_meetings_report,
)
from mcx_helpdesk.mcx_helpdesk.report.utils import run_sales_relationship, run_ticket_volume


def expect_error(error_type, call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except error_type:
        return
    raise AssertionError(f"Expected {error_type.__name__}")


def make_user(email: str, role: str):
    return frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": email.split("@")[0],
            "send_welcome_email": 0,
            "roles": [{"role": role}],
        }
    ).insert()


def make_ticket(customer: str, raised_by: str, subject: str, team: str = "Trading"):
    return frappe.get_doc(
        {
            "doctype": "HD Ticket",
            "subject": subject,
            "description": "Synthetic sales workspace acceptance scenario.",
            "customer": customer,
            "raised_by": raised_by,
            "agent_group": team,
            "sla": DEFAULT_SLA,
        }
    ).insert()


def main(site: str):
    if site != "mcx-sow-smoke.localhost":
        raise SystemExit("Run this test on the isolated MCX site.")
    frappe.init(site=site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        if "crm" not in frappe.get_installed_apps():
            raise AssertionError("CRM must be installed for sales workspace acceptance.")
        frappe.conf.mcx_helpdesk_demo_mode = True
        setup_demo_site()
        frappe.conf.mcx_helpdesk_demo_mode = False
        assert frappe.db.exists("Custom Field", "HD Customer-mcx_sales_owner")
        assert frappe.db.exists("Custom Field", "HD Customer-mcx_crm_organization")
        assert frappe.db.exists("Custom Field", "HD Customer-mcx_source_crm_lead")
        assert frappe.db.exists("Page", "mcx-sales-workspace")
        assert frappe.db.exists("Page", "mcx-mis-catalogue")
        assert frappe.db.exists("Page", "mcx-role-hub")
        assert frappe.db.exists("Workspace", "MCX Operations")
        assert frappe.db.exists("Report", "Daily Agenda and EOD Status")
        assert frappe.db.exists("Report", "Meetings Calendar")
        catalogue = get_mis_catalogue()
        mis_items = {row["sow_no"]: row for row in catalogue if row["section"] == "mis"}
        assert len(mis_items) == 14
        assert all(mis_items[number]["available"] for number in range(1, 12))
        assert all(not mis_items[number]["available"] for number in range(12, 15))
        assert frappe.db.exists(
            "Custom DocPerm", {"parent": "MCX Sales Ticket Note", "role": "Sales User", "create": 1}
        )
        assert frappe.db.exists(
            "Custom DocPerm", {"parent": "MCX Sales Conversion", "role": "Sales User", "create": 0}
        )
        assert frappe.db.exists(
            "Custom DocPerm", {"parent": "MCX Daily Agenda", "role": "Sales User", "create": 0}
        )

        owner = make_user("sales-owner@example.test", "Sales User")
        other_owner = make_user("sales-other@example.test", "Sales User")
        manager = make_user("sales-manager@example.test", "Sales Manager")
        lead = frappe.get_doc(
            {
                "doctype": "CRM Lead",
                "first_name": "Sita",
                "last_name": "Rao",
                "email": "sita.rao@mcx-sales.example.test",
                "organization": "MCX Sales Brokerage",
                "website": "https://mcx-sales.example.test",
                "lead_owner": owner.name,
            }
        ).insert()
        other_lead = frappe.get_doc(
            {
                "doctype": "CRM Lead",
                "first_name": "Other",
                "last_name": "Lead",
                "email": "other.lead@other-sales.example.test",
                "lead_owner": other_owner.name,
            }
        ).insert()
        person_one = frappe.get_doc(
            {
                "doctype": "CRM Lead",
                "first_name": "Duplicate",
                "last_name": "Person",
                "email": "duplicate.one@example.test",
                "lead_owner": owner.name,
            }
        ).insert()
        person_two = frappe.get_doc(
            {
                "doctype": "CRM Lead",
                "first_name": "Duplicate",
                "last_name": "Person",
                "email": "duplicate.two@example.test",
                "lead_owner": owner.name,
            }
        ).insert()
        frappe.get_doc(
            {
                "doctype": "Comment",
                "comment_type": "Comment",
                "reference_doctype": "CRM Lead",
                "reference_name": lead.name,
                "content": "Prospect asked for a mock settlement demonstration.",
            }
        ).insert(ignore_permissions=True)
        frappe.set_user(owner.name)
        sales_hub = get_role_hub()
        assert sales_hub["role_label"] == "Sales User"
        assert any(item["label"] == "Sales workspace" for section in sales_hub["sections"] for item in section["items"])
        assert not any(item["label"] == "Lifecycle approvals" for section in sales_hub["sections"] for item in section["items"])
        frappe.set_user("Administrator")
        admin_hub = get_role_hub()
        assert admin_hub["role_label"] == "System Manager"
        assert any(item["label"] == "Report Builder" for section in admin_hub["sections"] for item in section["items"])
        frappe.set_user(owner.name)
        expect_error(
            frappe.PermissionError,
            lambda: frappe.get_doc(
                {"doctype": "MCX Sales Conversion", "source_lead": lead.name}
            ).insert(),
        )
        conversion = convert_lead_to_member(lead.name)
        assert conversion["created"] and conversion["contact"]
        assert frappe.db.exists("CRM Organization", "MCX Sales Brokerage")
        member = frappe.get_doc("HD Customer", conversion["customer"])
        assert member.mcx_sales_owner == owner.name
        assert member.mcx_source_crm_lead == lead.name
        assert member.mcx_crm_organization == "MCX Sales Brokerage"
        assert member.domain == "mcx-sales.example.test"
        assert member.primary_contact == conversion["contact"]
        assert frappe.db.exists(
            "MCX Sales Conversion",
            {
                "source_lead": lead.name,
                "customer": member.name,
                "contact": conversion["contact"],
                "sales_owner": owner.name,
            },
        )
        assert frappe.db.exists(
            "Comment",
            {
                "reference_doctype": "CRM Lead",
                "reference_name": lead.name,
                "content": "Prospect asked for a mock settlement demonstration.",
            },
        )
        lead.reload()
        assert not lead.converted, (
            "Helpdesk member conversion must preserve CRM's separate deal conversion state."
        )
        retry = convert_lead_to_member(lead.name)
        assert not retry["created"] and retry["customer"] == conversion["customer"]
        assert len(frappe.get_all("MCX Sales Conversion", filters={"source_lead": lead.name})) == 1
        assert len(frappe.get_list("MCX Sales Conversion", fields=["name"])) == 1
        expect_error(frappe.PermissionError, convert_lead_to_member, other_lead.name)
        person_one_member = convert_lead_to_member(person_one.name)
        person_two_member = convert_lead_to_member(person_two.name)
        assert person_one_member["customer"] != person_two_member["customer"]

        frappe.set_user("Administrator")
        member = frappe.get_doc(
            {
                "doctype": "HD Customer",
                "customer_name": "MCX Sales Member",
                "domain": "sales-member.example.test",
                "mcx_sales_owner": owner.name,
            }
        ).insert()
        other_member = frappe.get_doc(
            {
                "doctype": "HD Customer",
                "customer_name": "MCX Other Sales Member",
                "domain": "other-sales-member.example.test",
                "mcx_sales_owner": other_owner.name,
            }
        ).insert()
        ticket = make_ticket(member.name, owner.name, "Synthetic sales support summary")
        other_ticket = make_ticket(other_member.name, other_owner.name, "Other owner ticket")
        frappe.get_doc(
            {
                "doctype": "MCX Intake Event",
                "event_key": "mis-channel-api-smoke",
                "channel": "API",
                "payload_digest": "synthetic-smoke-digest",
                "ticket": ticket.name,
            }
        ).insert()
        report_agent = make_user("mis-trading-agent@example.test", "Agent")
        frappe.get_doc(
            {"doctype": "HD Agent", "user": report_agent.name, "agent_name": "MIS Trading Agent"}
        ).insert()
        trading = frappe.get_doc("HD Team", "Trading")
        if not any(row.user == report_agent.name for row in trading.users):
            trading.append("users", {"user": report_agent.name})
            trading.save()
        frappe.set_user(report_agent.name)
        agent_hub = get_role_hub()
        assert agent_hub["role_label"] == "Agent"
        assert any(item["label"] == "Ticket queue" for section in agent_hub["sections"] for item in section["items"])
        assert not any(item["label"] == "Lifecycle approvals" for section in agent_hub["sections"] for item in section["items"])
        frappe.set_user("Administrator")
        restricted_agent = make_user("mis-restricted-agent@example.test", "Agent")
        frappe.get_doc(
            {
                "doctype": "HD Agent",
                "user": restricted_agent.name,
                "agent_name": "MIS Restricted Agent",
            }
        ).insert()
        restricted_team = frappe.get_doc(
            {
                "doctype": "HD Team",
                "team_name": "MIS Restricted Team",
                "users": [{"user": restricted_agent.name}],
            }
        ).insert()
        hidden_ticket = make_ticket(
            other_member.name,
            other_owner.name,
            "Must not appear in Trading reports",
            restricted_team.name,
        )

        admin_report_filters = {
            "from_date": add_to_date(getdate(now_datetime()), days=-30).isoformat(),
            "to_date": getdate(now_datetime()).isoformat(),
        }
        report_filters = {
            "Ticket Volume and Trend": {**admin_report_filters, "group_by": "Daily"},
            "SLA Compliance": admin_report_filters,
            "Escalation and Breach": admin_report_filters,
            "Ageing and Backlog": admin_report_filters,
            "Team Workload": admin_report_filters,
            "Member 360 History": {**admin_report_filters, "customer": member.name},
            "Top Issues and Repeat Queries": admin_report_filters,
            "Revoked Tickets and Child-Ticket Tracker": admin_report_filters,
            "Sales Relationship Report": admin_report_filters,
        }
        for report_name, filters in report_filters.items():
            result = run_query_report(report_name, filters=filters)
            assert result["columns"], f"{report_name} did not return report columns"

        frappe.set_user(owner.name)
        members = list_my_members()
        assert any(row.name == member.name for row in members)
        assert not any(row.name == other_member.name for row in members)
        summary = get_member_tickets(member.name)
        assert len(summary["tickets"]) == 1, summary
        assert summary["tickets"][0]["name"] == ticket.name, summary
        sales_report_columns, sales_report_rows, _message, _chart = run_sales_relationship(
            {
                "from_date": add_to_date(getdate(now_datetime()), days=-30).isoformat(),
                "to_date": getdate(now_datetime()).isoformat(),
            }
        )
        assert sales_report_columns
        assert any(
            row["record_type"] == "Member" and row["member"] == member.name
            for row in sales_report_rows
        )
        assert any(
            row["record_type"] == "Prospect" and row["member"] == lead.name
            for row in sales_report_rows
        )
        query_result = run_query_report(
            "Sales Relationship Report",
            filters={
                "from_date": add_to_date(getdate(now_datetime()), days=-30).isoformat(),
                "to_date": getdate(now_datetime()).isoformat(),
            },
        )
        assert any(row["member"] == member.name for row in query_result["result"])
        sales_catalogue = get_mis_catalogue()
        sales_items = {row["sow_no"]: row for row in sales_catalogue if row["section"] == "mis"}
        assert not sales_items[1]["available"] and sales_items[9]["available"]
        assert not sales_items[10]["available"] and sales_items[11]["available"]
        assert set(summary["tickets"][0]) == {"name", "subject", "status", "priority", "modified"}
        assert not frappe.has_permission("HD Ticket", "read", doc=ticket)
        expect_error(frappe.PermissionError, ticket.check_permission, "read")
        expect_error(
            frappe.PermissionError,
            frappe.get_list,
            "HD Ticket",
            fields=["name"],
            filters={"customer": member.name},
        )
        expect_error(frappe.PermissionError, get_member_tickets, other_member.name)
        expect_error(frappe.ValidationError, get_member_tickets, "")
        expect_error(frappe.PermissionError, add_ticket_note, other_ticket.name, "Cross-owner note")
        expect_error(frappe.ValidationError, add_ticket_note, ticket.name, " ")
        expect_error(frappe.ValidationError, add_ticket_note, ticket.name, "x" * 2001)

        created = add_ticket_note(ticket.name, "Member requested a follow-up after market close.")
        notes = list_ticket_notes(ticket.name)
        assert len(notes) == 1 and notes[0]["name"] == created["name"]
        expect_error(frappe.PermissionError, list_ticket_notes, other_ticket.name)
        frappe.get_doc("MCX Sales Ticket Note", created["name"]).check_permission("read")
        frappe.set_user(other_owner.name)
        assert not frappe.get_list("MCX Sales Ticket Note", fields=["name"])
        assert not frappe.get_list("MCX Sales Conversion", fields=["name"])
        other_sales_rows = run_sales_relationship(
            {
                "from_date": add_to_date(getdate(now_datetime()), days=-30).isoformat(),
                "to_date": getdate(now_datetime()).isoformat(),
            }
        )[1]
        assert not any(row["member"] in {member.name, lead.name} for row in other_sales_rows)
        frappe.set_user(report_agent.name)
        frappe.db.set_single_value("HD Settings", "restrict_tickets_by_agent_group", 1)
        frappe.db.set_single_value("HD Settings", "do_not_restrict_tickets_without_an_agent_group", 0)
        report_from = add_to_date(getdate(now_datetime()), days=-30)
        report_to = getdate(now_datetime())
        allowed_tickets = frappe.get_list(
            "HD Ticket",
            filters={"creation": ["between", [report_from, add_to_date(report_to, days=1)]]},
            pluck="name",
            limit_page_length=5001,
            ignore_permissions=False,
        )
        assert hidden_ticket.name not in allowed_tickets
        volume_columns, volume_rows, _message, _chart = run_ticket_volume(
            {
                "from_date": report_from.isoformat(),
                "to_date": report_to.isoformat(),
                "group_by": "Daily",
            }
        )
        assert volume_columns and sum(row["tickets"] for row in volume_rows) == len(allowed_tickets)
        _channel_columns, channel_rows, _message, _chart = run_ticket_volume(
            {
                "from_date": report_from.isoformat(),
                "to_date": report_to.isoformat(),
                "group_by": "Channel",
            }
        )
        assert any(row["bucket"] == "API" and row["tickets"] >= 1 for row in channel_rows)
        assert frappe.has_permission("HD Ticket", "report")
        query_result = run_query_report(
            "Ticket Volume and Trend",
            filters={
                "from_date": report_from.isoformat(),
                "to_date": report_to.isoformat(),
                "group_by": "Daily",
            },
        )
        ticket_count_idx = next(
            idx for idx, column in enumerate(query_result["columns"]) if column["fieldname"] == "tickets"
        )
        query_ticket_count = sum(
            row["tickets"] if isinstance(row, dict) else row[ticket_count_idx]
            for row in query_result["result"]
            if not (isinstance(row, list) and row and row[0] == "Total")
        )
        assert query_ticket_count == len(allowed_tickets), {
            "query_ticket_count": query_ticket_count,
            "allowed_ticket_count": len(allowed_tickets),
            "query_result": query_result["result"],
            "allowed_tickets": allowed_tickets,
        }
        expect_error(
            frappe.PermissionError,
            frappe.get_doc("MCX Sales Ticket Note", created["name"]).check_permission,
            "read",
        )
        expect_error(frappe.PermissionError, list_ticket_notes, ticket.name)
        frappe.set_user("Guest")
        expect_error(frappe.PermissionError, list_my_members)
        frappe.set_user(owner.name)
        mutable_note = frappe.get_doc("MCX Sales Ticket Note", created["name"])
        mutable_note.content = "Changed history"
        expect_error(frappe.PermissionError, mutable_note.save)

        frappe.set_user("Administrator")
        task = frappe.get_doc(
            {
                "doctype": "CRM Task",
                "title": "Prepare synthetic settlement follow-up",
                "assigned_to": owner.name,
                "status": "Todo",
                "due_date": add_to_date(now_datetime(), hours=1),
            }
        ).insert()
        event = frappe.get_doc(
            {
                "doctype": "Event",
                "subject": "Synthetic member review meeting",
                "event_category": "Meeting",
                "event_type": "Private",
                "starts_on": add_to_date(now_datetime(), hours=2),
                "ends_on": add_to_date(now_datetime(), hours=3),
                "status": "Open",
                "send_reminder": 1,
                "event_participants": [
                    {"reference_doctype": "User", "reference_docname": owner.name, "email": owner.name}
                ],
            }
        ).insert()
        canceled_event = frappe.get_doc(
            {
                "doctype": "Event",
                "subject": "Canceled synthetic meeting",
                "event_category": "Meeting",
                "event_type": "Private",
                "starts_on": add_to_date(now_datetime(), hours=4),
                "ends_on": add_to_date(now_datetime(), hours=5),
                "status": "Cancelled",
                "event_participants": [
                    {"reference_doctype": "User", "reference_docname": owner.name, "email": owner.name}
                ],
            }
        ).insert()
        frappe.get_doc(
            {
                "doctype": "CRM Task",
                "title": "Follow up after synthetic member review",
                "assigned_to": owner.name,
                "status": "Todo",
                "due_date": add_to_date(now_datetime(), days=1),
                "reference_doctype": "Event",
                "reference_docname": event.name,
            }
        ).insert()
        frappe.get_doc(
            {
                "doctype": "CRM Task",
                "title": "Canceled synthetic meeting follow-up",
                "assigned_to": owner.name,
                "status": "Canceled",
                "due_date": add_to_date(now_datetime(), days=1),
                "reference_doctype": "Event",
                "reference_docname": event.name,
            }
        ).insert()
        ticket.reload()
        ticket.response_by = add_to_date(now_datetime(), hours=1)
        ticket.resolution_by = add_to_date(now_datetime(), hours=4)
        ticket.mcx_sla_risk_level = "Warning"
        ticket.mcx_sla_risk_target = "First Response"
        ticket.save()
        frappe.set_user(owner.name)
        agenda = open_daily_agenda(getdate(now_datetime()).isoformat())
        expect_error(
            frappe.PermissionError,
            lambda: frappe.get_doc(
                {
                    "doctype": "MCX Daily Agenda",
                    "agenda_key": f"forged-{owner.name}",
                    "agenda_date": getdate(now_datetime()),
                    "sales_owner": owner.name,
                }
            ).insert(),
        )
        assert {row["source_doctype"] for row in agenda["items"]} == {
            "HD Ticket",
            "CRM Task",
            "Event",
        }, agenda["items"]
        assert len(agenda["items"]) == 4
        assert any(row["source_name"] == event.name for row in agenda["items"])
        assert not any(row["source_name"] == canceled_event.name for row in agenda["items"])
        assert any(row["source_name"] == task.name for row in agenda["items"])
        ticket_item = next(row for row in agenda["items"] if row["source_name"] == ticket.name)
        outcome = update_agenda_outcome(
            agenda["name"], ticket_item["name"], "Done", "Member confirmed the response."
        )
        assert outcome["outcome"] == "Done" and outcome["outcome_by"] == owner.name and outcome["outcome_at"]
        refreshed = open_daily_agenda(getdate(now_datetime()).isoformat())
        assert len(refreshed["items"]) == 4
        retained_ticket = next(row for row in refreshed["items"] if row["source_name"] == ticket.name)
        assert retained_ticket["outcome"] == "Done"
        assert refreshed["name"] == agenda["name"]
        assert frappe.db.count("MCX Daily Agenda", {"agenda_key": agenda["name"]}) == 1
        frappe.set_user("Administrator")
        ticket.reload()
        ticket.mcx_sla_risk_level = None
        ticket.save()
        frappe.set_user(owner.name)
        empty_date = add_to_date(getdate(now_datetime()), years=-1)
        empty_agenda = open_daily_agenda(empty_date.isoformat())
        assert not empty_agenda["items"]
        cross_day_agenda = open_daily_agenda(add_to_date(getdate(now_datetime()), days=-1).isoformat())
        assert cross_day_agenda["name"] != agenda["name"]
        frappe.set_user(other_owner.name)
        expect_error(
            frappe.PermissionError,
            update_agenda_outcome,
            agenda["name"],
            ticket_item["name"],
            "Done",
            "Cross-owner",
        )
        frappe.set_user(owner.name)
        frappe.set_user(manager.name)
        manager_hub = get_role_hub()
        assert manager_hub["role_label"] == "Sales Manager"
        assert any(item["label"] == "Team agenda summary" for section in manager_hub["sections"] for item in section["items"])
        summary = get_team_agenda_summary(getdate(now_datetime()).isoformat())
        assert len(summary) == 1 and summary[0]["sales_owner"] == owner.name and summary[0]["done"] == 1
        _columns, empty_report_rows, _empty_report_message, _chart = run_agenda_report(
            {"agenda_date": empty_date.isoformat()}
        )
        assert len(empty_report_rows) == 1 and empty_report_rows[0]["total"] == 0
        report_columns, report_rows, _message, _chart = run_agenda_report(
            {"agenda_date": getdate(now_datetime()).isoformat()}
        )
        assert report_columns and len(report_rows) == 1 and report_rows[0]["done"] == 1
        query_result = run_query_report(
            "Daily Agenda and EOD Status", filters={"agenda_date": getdate(now_datetime()).isoformat()}
        )
        assert query_result["result"][0]["done"] == 1
        frappe.set_user(owner.name)
        from_date = getdate(now_datetime()).isoformat()
        to_date = add_to_date(getdate(now_datetime()), days=7).isoformat()
        meeting_columns, meeting_rows, _message, _chart = run_meetings_report(
            {"from_date": from_date, "to_date": to_date}
        )
        meeting_row = next(row for row in meeting_rows if row["name"] == event.name)
        assert meeting_columns and meeting_row["follow_ups"] == "1 open / 0 done / 1 canceled"
        query_result = run_query_report(
            "Meetings Calendar", filters={"from_date": from_date, "to_date": to_date}
        )
        assert any(row["name"] == event.name for row in query_result["result"])
        expect_error(
            frappe.ValidationError,
            run_meetings_report,
            {"from_date": to_date, "to_date": from_date},
        )
        expect_error(
            frappe.ValidationError,
            run_meetings_report,
            {"from_date": "2020-01-01", "to_date": "2022-01-01"},
        )
        expect_error(
            frappe.PermissionError,
            run_agenda_report,
            {"agenda_date": getdate(now_datetime()).isoformat()},
        )
        frappe.set_user(other_owner.name)
        other_meetings = run_meetings_report({"from_date": from_date, "to_date": to_date})[1]
        assert not any(row["name"] == event.name for row in other_meetings)

        frappe.set_user("Administrator")
        agent = make_user("sales-acceptance-agent@example.test", "Agent")
        frappe.get_doc(
            {"doctype": "HD Agent", "user": agent.name, "agent_name": "Sales Acceptance Agent"}
        ).insert()
        frappe.set_user(agent.name)
        assert frappe.get_doc("MCX Sales Ticket Note", created["name"]).content.startswith("Member requested")
        frappe.set_user("Guest")
        expect_error(frappe.PermissionError, get_role_hub)
        frappe.set_user("Administrator")
        print(
            "PASS sales page/conversion/notes; owner-scoped agenda, EOD and meeting reports; privacy, filtering and manager summary"
        )
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main(sys.argv[1])
