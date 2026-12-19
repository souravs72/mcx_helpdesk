"""Seed the local MCX showcase without changing existing site policies."""

from secrets import token_urlsafe

import frappe
from frappe.utils import add_days, now_datetime

from mcx_helpdesk.mcx_helpdesk.governance import archive_ticket
from mcx_helpdesk.showcase_config import showcase_enabled
from mcx_helpdesk.setup.install import ensure_agent

PREFIX = "[MCX SHOWCASE]"
TEAM = "MCX Showcase Support"
ISSUE = "MCX Showcase Retention"
MEMBER = "MCX Showcase Brokerage"
DOMAIN = "mcx-showcase.example.test"
ROLES = {
	"agent": ["Agent"],
	"supervisor": ["Agent", "Agent Manager"],
	"sales": ["Sales User"],
	"sales-manager": ["Sales Manager"],
	"report-manager": ["Report Manager"],
	"member": ["HD Customer"],
	"member-manager": ["HD Customer Manager"],
}


def address(person):
	return f"{person}@{DOMAIN}"


def _get_or_insert(doctype, filters, values, name=None):
	existing = frappe.db.exists(doctype, filters)
	if existing:
		return frappe.get_doc(doctype, existing)
	return frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True, set_name=name)


def _people():
	for person, roles in ROLES.items():
		user = address(person)
		_get_or_insert("User", user, {
			"email": user, "first_name": f"MCX Showcase {person.replace('-', ' ').title()}",
			"user_type": "Website User" if person.startswith("member") else "System User",
			"roles": [{"role": role} for role in roles], "send_welcome_email": 0,
			"new_password": token_urlsafe(32),
		})
	for person in ("agent", "supervisor"):
		ensure_agent(address(person), f"MCX Showcase {person.title()}")
	_get_or_insert("HD Team", TEAM, {"team_name": TEAM, "users": [
		{"user": address("agent")}, {"user": address("supervisor")},
	]})
	contacts = []
	for person in ("member", "member-manager"):
		email = address(person)
		contact = _get_or_insert("Contact", {"user": email}, {
			"first_name": f"MCX Showcase {person.title()}", "user": email,
			"email_ids": [{"email_id": email, "is_primary": 1}],
		})
		contacts.append({"contact_name": contact.name, "is_manager": int(person == "member-manager")})
	customer = _get_or_insert("HD Customer", {"customer_name": MEMBER}, {
		"customer_name": MEMBER, "contacts": contacts, "primary_contact": contacts[0]["contact_name"],
		"mcx_sales_owner": address("sales"),
	})
	return customer, contacts[0]["contact_name"]


def _ticket(label, description, customer, contact, *, live_ai=False):
	subject = f"{PREFIX} {label}"
	existing = frappe.db.exists("HD Ticket", {"subject": subject, "customer": customer})
	if existing:
		return frappe.get_doc("HD Ticket", existing)
	doc = frappe.get_doc({
		"doctype": "HD Ticket", "subject": subject, "description": description,
		"customer": customer, "contact": contact, "raised_by": address("member"),
		"agent_group": TEAM, "ticket_type": ISSUE, "via_customer_portal": 1,
	})
	if not live_ai:
		# The explicit issue and team tags keep fixture classification deterministic.
		doc.subject = f"[TEAM:{TEAM}][TYPE:{ISSUE}] {subject}"
	doc.insert(ignore_permissions=True)
	# Assignment hooks can update the ticket timestamp during insert.
	doc.reload()
	return doc


def setup_showcase():
	if not showcase_enabled():
		frappe.throw(frappe._("Enable the showcase on this demo site before seeding."))
	frappe.only_for("System Manager")
	frappe.flags.initial_sync = True
	frappe.flags.mute_emails = True
	customer, contact = _people()
	_get_or_insert("HD Ticket Type", ISSUE, {"description": "Synthetic archive scenarios"}, name=ISSUE)
	tickets = {
		"ai": _ticket("Practice terminal access", "Synthetic member cannot sign in after a password reset. Ask for the displayed error and time.", customer.name, contact, live_ai=True),
		"approval": _ticket("Close request awaiting supervisor", "Synthetic settlement callback completed. Review the request before closing.", customer.name, contact),
		"archive": _ticket("Archived settlement query", "Synthetic query resolved after sending a settlement statement to the practice member.", customer.name, contact),
		"hold": _ticket("Retained evidence under legal hold", "Synthetic order dispute under review. Preserve the conversation.", customer.name, contact),
		"open": _ticket("Order rejection needs investigation", "Synthetic order was rejected before market opening. Confirm the error and investigate.", customer.name, contact),
	}
	# Route the demo ticket to its dedicated team after recording the live AI outcome.
	ai = tickets["ai"]
	if ai.agent_group != TEAM:
		ai.agent_group = TEAM
		ai.save(ignore_permissions=True)
	policy = _get_or_insert("MCX Retention Policy", {"ticket_type": ISSUE}, {
		"ticket_type": ISSUE, "archive_after_days": 7, "enabled": 1, "policy_reference": PREFIX,
	})
	stage_governance_scenarios(tickets, policy)

	ai_ticket = tickets["ai"].name
	from mcx_helpdesk.mcx_helpdesk.ai_assist import is_ai_enabled

	if is_ai_enabled("suggest_reply") and not frappe.db.exists("MCX AI Outcome", {"ticket": ai_ticket, "kind": "Reply Generated"}):
		from mcx_helpdesk.api.ai import get_suggested_reply

		get_suggested_reply(ai_ticket)
	_get_or_insert("MCX Reporting Evidence", {"reference": f"{PREFIX} CTI practice incident"}, {
		"category": "Incident and Channel", "observed_on": frappe.utils.today(), "source": "Phone",
		"reference": f"{PREFIX} CTI practice incident", "metric": "Synthetic connector timeout",
		"outcome": "Recovered", "details": "Synthetic evidence. Callback retry succeeded.",
	})
	_get_or_insert("CRM Lead", {"email": f"prospect@{DOMAIN}"}, {
		"first_name": "MCX Showcase Prospect", "email": f"prospect@{DOMAIN}", "lead_owner": address("sales"),
		"organization": "MCX Showcase Prospective Broker",
	})
	start = add_days(now_datetime(), 1)
	event = _get_or_insert("Event", {"subject": f"{PREFIX} Settlement follow-up"}, {
		"subject": f"{PREFIX} Settlement follow-up", "starts_on": start, "ends_on": start,
		"event_type": "Private", "event_category": "Meeting", "send_reminder": 0,
	})
	# Frappe sets owner on insertion to the seeding session user.
	if event.owner == "Administrator":
		event.db_set("owner", address("sales"))
	if event.owner == address("sales") and event.event_category in (None, "", "Event"):
		event.event_category = "Meeting"
		event.save(ignore_permissions=True)
	_get_or_insert("MCX Problem", {"title": f"{PREFIX} Repeated practice order rejection"}, {
		"title": f"{PREFIX} Repeated practice order rejection", "description": "Synthetic incident for the RCA walkthrough.",
		"root_cause": "Practice client used a stale session.", "workaround": "Reconnect the practice client.",
		"linked_incidents": [{"incident": tickets["open"].name}],
	})
	_get_or_insert("MCX Change Request", {"title": f"{PREFIX} Practice session health check"}, {
		"title": f"{PREFIX} Practice session health check", "description": "Synthetic proposed change.",
		"implementation_plan": "Add a pre-session check in the practice environment.",
		"rollback_plan": "Disable the check.", "affected_tickets": [{"ticket": tickets["open"].name}],
	})
	return {key: ticket.name for key, ticket in tickets.items()}


def stage_governance_scenarios(tickets, policy, archive_age=10):
	for key in ("archive", "hold"):
		ticket = tickets[key]
		if not frappe.db.exists("Comment", {"reference_doctype": "HD Ticket", "reference_name": ticket.name, "content": f"{PREFIX} Synthetic resolution confirmed."}):
			ticket.add_comment("Comment", f"{PREFIX} Synthetic resolution confirmed.")
		if ticket.status_category != "Resolved":
			frappe.db.set_value("HD Ticket", ticket.name, {"status": "Resolved", "status_category": "Resolved",
				"resolution_date": add_days(now_datetime(), -archive_age)})
	if not frappe.db.exists("MCX Legal Hold", {"ticket": tickets["hold"].name}):
		_get_or_insert("MCX Legal Hold", {"ticket": tickets["hold"].name}, {
			"ticket": tickets["hold"].name, "reason": f"{PREFIX} Preserve the synthetic order dispute evidence.", "active": 1,
		})
	archive_ticket(tickets["archive"].name, policy)
	if not frappe.db.exists("MCX Ticket Approval", {"ticket": tickets["approval"].name}):
		request = frappe.get_doc({
			"doctype": "MCX Ticket Approval", "ticket": tickets["approval"].name, "action": "Close",
			"target_status": "Resolved", "source_status": tickets["approval"].status,
			"reason": f"{PREFIX} Synthetic settlement callback completed.", "status": "Pending",
			"requested_by": address("agent"), "requested_on": now_datetime(),
		})
		request.flags.mcx_approval_api = True
		request.insert(ignore_permissions=True)

