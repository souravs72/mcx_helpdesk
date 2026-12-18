# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""MCX Helpdesk demo master data — run explicitly on any site."""

from __future__ import annotations

import frappe
from frappe.desk.form.assign_to import add as assign_to
from frappe.utils import add_to_date, now_datetime

from mcx_helpdesk.constants import TEAMS
from mcx_helpdesk.setup.demo import require_demo_mode
from mcx_helpdesk.setup.install import ensure_agent, ensure_team, ensure_user

AGENTS = [
	{"email": "mcx.it.agent@example.test", "full_name": "MCX IT Agent", "team": "IT"},
	{"email": "mcx.trading.agent@example.test", "full_name": "MCX Trading Agent", "team": "Trading"},
	{"email": "mcx.clearing.agent@example.test", "full_name": "MCX Clearing Agent", "team": "Clearing"},
	{"email": "mcx.compliance.agent@example.test", "full_name": "MCX Compliance Agent", "team": "Compliance"},
]

CUSTOMERS = [
	{"customer_name": "Ascra Technologies", "domain": "ascra.com"},
	{"customer_name": "Alpha Brokers", "domain": "alphabrokers.example.test"},
	{"customer_name": "Silver Trading Co", "domain": "silvertrading.example.test"},
	{"customer_name": "Golden Commodities Ltd", "domain": "goldencommodities.example.test"},
]

CONTACTS = [
	{
		"first_name": "Ahmad",
		"last_name": "Rehan",
		"email": "mcx.member@example.test",
		"customer": "Ascra Technologies",
	},
	{
		"first_name": "Priya",
		"last_name": "Sharma",
		"email": "priya@alphabrokers.example.test",
		"customer": "Alpha Brokers",
	},
	{
		"first_name": "Rajesh",
		"last_name": "Mehta",
		"email": "rajesh@silvertrading.example.test",
		"customer": "Silver Trading Co",
	},
	{
		"first_name": "Fatima",
		"last_name": "Khan",
		"email": "fatima@goldencommodities.example.test",
		"customer": "Golden Commodities Ltd",
	},
]

ARTICLE_CATEGORIES = [
	{"category_name": "IT Support", "description": "Portal access, login, and system issues"},
	{"category_name": "Trading Operations", "description": "Order entry, margin, and trading queries"},
	{"category_name": "Clearing & Settlement", "description": "Settlement, payout, and clearing processes"},
	{"category_name": "Compliance", "description": "KYC, regulatory reporting, and compliance"},
]

ARTICLES = [
	{
		"title": "How to Reset Your MCX Member Portal Password",
		"category": "IT Support",
		"status": "Published",
		"content": """
<h3>Steps to reset your password</h3>
<ol>
<li>Go to the MCX Member Portal login page.</li>
<li>Click <strong>Forgot Password</strong>.</li>
<li>Enter your registered email and submit.</li>
<li>Follow the link in the email within 30 minutes.</li>
</ol>
<p>If you still cannot login, email support with subject tags:
<code>[DEPT:IT][TYPE:Portal Access][SUB:Password Reset]</code></p>
""",
	},
	{
		"title": "Understanding Order Rejections on MCX",
		"category": "Trading Operations",
		"status": "Published",
		"content": """
<h3>Common order rejection reasons</h3>
<ul>
<li><strong>Insufficient margin</strong> — fund your account or reduce quantity.</li>
<li><strong>Price out of range</strong> — order price exceeds the daily price band.</li>
<li><strong>Session closed</strong> — order placed outside trading hours.</li>
</ul>
<p>For support, use: <code>[DEPT:Trading][TYPE:Order Entry][SUB:Order Rejection]</code></p>
""",
	},
	{
		"title": "Settlement and Payout Timelines",
		"category": "Clearing & Settlement",
		"status": "Published",
		"content": """
<h3>Standard timelines</h3>
<ul>
<li><strong>T+1 settlement</strong> for most commodity contracts.</li>
<li><strong>Payouts</strong> are processed within 2 business days after settlement.</li>
<li>Delays may occur on bank holidays or pending KYC verification.</li>
</ul>
<p>Report delays with: <code>[DEPT:Clearing][TYPE:Settlement][SUB:Settlement Delay]</code></p>
""",
	},
	{
		"title": "KYC Document Submission Guide",
		"category": "Compliance",
		"status": "Published",
		"content": """
<h3>Required documents</h3>
<ul>
<li>PAN card (mandatory)</li>
<li>Address proof (Aadhaar / utility bill)</li>
<li>Bank account proof (cancelled cheque)</li>
<li>Authorized signatory list (for corporates)</li>
</ul>
<p>Submit updates via email: <code>[DEPT:Compliance][TYPE:KYC][SUB:KYC Update]</code></p>
""",
	},
]

DEMO_TICKETS = [
	{
		"subject": "Member portal login failing after password reset",
		"description": "Member reports invalid credentials after completing password reset for Alpha Brokers trading account.",
		"priority": "High",
		"ticket_type": "IT - Portal Access",
		"sub_issue_type": "Login Issue",
		"agent_group": "IT",
		"customer": "Alpha Brokers",
		"contact_email": "priya@alphabrokers.example.test",
		"status": "Open",
		"assign_to": "mcx.it.agent@example.test",
	},
	{
		"subject": "Order rejected — insufficient margin for GOLDM contract",
		"description": "Order for 2 lots GOLDM rejected at 09:42 IST. Member requests margin utilisation breakdown.",
		"priority": "Medium",
		"ticket_type": "Trading - Order Entry",
		"sub_issue_type": "Order Rejection",
		"agent_group": "Trading",
		"customer": "Silver Trading Co",
		"contact_email": "rajesh@silvertrading.example.test",
		"status": "Open",
		"assign_to": "mcx.trading.agent@example.test",
	},
	{
		"subject": "T+1 settlement not reflected for 10-Jun trades",
		"description": "Golden Commodities Ltd confirms bank credit not received for trades settled on 10-Jun.",
		"priority": "High",
		"ticket_type": "Clearing - Settlement",
		"sub_issue_type": "Settlement Delay",
		"agent_group": "Clearing",
		"customer": "Golden Commodities Ltd",
		"contact_email": "fatima@goldencommodities.example.test",
		"status": "Replied",
		"assign_to": "mcx.clearing.agent@example.test",
		"first_responded_hours_ago": 2,
	},
	{
		"subject": "KYC update pending — PAN document re-upload",
		"description": "Member uploaded revised PAN for Ascra Technologies corporate account; status still showing pending.",
		"priority": "High",
		"ticket_type": "Compliance - KYC",
		"sub_issue_type": "KYC Update",
		"agent_group": "Compliance",
		"customer": "Ascra Technologies",
		"contact_email": "mcx.member@example.test",
		"status": "Open",
		"assign_to": "mcx.compliance.agent@example.test",
	},
	{
		"subject": "Trading terminal disconnect during market hours",
		"description": "Multiple users from Alpha Brokers lost connectivity to the trading terminal between 11:00–11:20 IST.",
		"priority": "Urgent",
		"ticket_type": "IT - System Downtime",
		"sub_issue_type": "System Outage",
		"agent_group": "IT",
		"customer": "Alpha Brokers",
		"contact_email": "priya@alphabrokers.example.test",
		"status": "Open",
		"assign_to": "mcx.it.agent@example.test",
	},
	{
		"subject": "Payout pending for MCX-CPO settlement cycle",
		"description": "Silver Trading Co awaiting payout confirmation for CPO settlement dated 08-Jun.",
		"priority": "High",
		"ticket_type": "Clearing - Payout",
		"sub_issue_type": "Payout Pending",
		"agent_group": "Clearing",
		"customer": "Silver Trading Co",
		"contact_email": "rajesh@silvertrading.example.test",
		"status": "Resolved",
		"assign_to": "mcx.clearing.agent@example.test",
		"first_responded_hours_ago": 26,
		"resolved_hours_ago": 4,
	},
	{
		"subject": "Monthly regulatory filing — open interest report",
		"description": "Compliance team query on format for June open interest submission to MCX.",
		"priority": "Medium",
		"ticket_type": "Compliance - Reporting",
		"sub_issue_type": "Regulatory Filing",
		"agent_group": "Compliance",
		"customer": "Golden Commodities Ltd",
		"contact_email": "fatima@goldencommodities.example.test",
		"status": "Open",
		"assign_to": "mcx.compliance.agent@example.test",
	},
	{
		"subject": "Margin query — peak margin vs available balance",
		"description": "Rajesh Mehta requests clarification on peak margin calculation for SILVERM positions.",
		"priority": "Medium",
		"ticket_type": "Trading - Margin Query",
		"sub_issue_type": "Price Mismatch",
		"agent_group": "Trading",
		"customer": "Silver Trading Co",
		"contact_email": "rajesh@silvertrading.example.test",
		"status": "Closed",
		"assign_to": "mcx.trading.agent@example.test",
		"first_responded_hours_ago": 72,
		"resolved_hours_ago": 48,
	},
]

def seed_mcx_demo_data():
	"""Create teams, agents, customers, contacts, knowledge base, and sample tickets."""
	require_demo_mode()
	seed_teams_and_agents()
	seed_customers()
	seed_contacts()
	seed_knowledge_base()
	ticket_count = seed_demo_tickets()
	problem_count, change_count = seed_itil_demo_records()

	frappe.clear_cache()
	return {
		"teams": len(TEAMS),
		"agents": len(AGENTS),
		"customers": len(CUSTOMERS),
		"contacts": len(CONTACTS),
		"articles": len(ARTICLES),
		"tickets": ticket_count,
		"problems": problem_count,
		"changes": change_count,
	}


def seed_itil_demo_records() -> tuple[int, int]:
	"""Create one linked Problem and independently approved Change for the demo."""
	require_demo_mode()
	from mcx_helpdesk.mcx_helpdesk.itil import decide_change_request, request_change_approval

	incident_names = [
		frappe.db.get_value(
			"HD Ticket", {"subject": subject, "raised_by": email}, "name"
		)
		for subject, email in (
			("Trading terminal disconnect during market hours", "priya@alphabrokers.example.test"),
			("Order rejected — insufficient margin for GOLDM contract", "rajesh@silvertrading.example.test"),
		)
	]
	incident_names = [name for name in incident_names if name]
	if not incident_names:
		return 0, 0
	for incident_name in incident_names:
		ticket = frappe.get_doc("HD Ticket", incident_name)
		if ticket.mcx_work_record_type != "Incident":
			ticket.mcx_work_record_type = "Incident"
			ticket.save(ignore_permissions=True)
	service_request = frappe.db.get_value(
		"HD Ticket",
		{"subject": "KYC update pending — PAN document re-upload", "raised_by": "mcx.member@example.test"},
		"name",
	)
	if service_request:
		ticket = frappe.get_doc("HD Ticket", service_request)
		if ticket.mcx_work_record_type != "Service Request":
			ticket.mcx_work_record_type = "Service Request"
			ticket.save(ignore_permissions=True)

	problem_title = "MCX trading gateway reliability"
	problem_name = frappe.db.get_value("MCX Problem", {"title": problem_title}, "name")
	problem_created = 0
	if problem_name:
		problem = frappe.get_doc("MCX Problem", problem_name)
		linked = {row.incident for row in problem.linked_incidents}
		changed = False
		for incident_name in incident_names:
			if incident_name not in linked:
				problem.append("linked_incidents", {"incident": incident_name})
				changed = True
		if changed:
			problem.save(ignore_permissions=True)
	else:
		problem = frappe.get_doc(
			{
				"doctype": "MCX Problem",
				"title": problem_title,
				"description": "Related order-entry interruptions require a common gateway root-cause investigation.",
				"status": "Investigation",
				"priority": "High",
				"linked_incidents": [{"incident": name} for name in incident_names],
			}
		).insert(ignore_permissions=True)
		problem_created = 1

	change_title = "MCX trading gateway standby failover"
	change_name = frappe.db.get_value("MCX Change Request", {"title": change_title}, "name")
	change_created = 0
	if not change_name:
		change = frappe.get_doc(
			{
				"doctype": "MCX Change Request",
				"title": change_title,
				"change_type": "Normal",
				"risk": "Medium",
				"description": "Exercise a controlled standby route for the synthetic trading gateway.",
				"implementation_plan": "Switch the route in the demo adapter and verify order acknowledgement.",
				"rollback_plan": "Restore the original route and verify order acknowledgement.",
				"affected_problem": problem.name,
				"affected_tickets": [{"ticket": name} for name in incident_names],
			}
		).insert(ignore_permissions=True)
		change_name = change.name
		change_created = 1
	change = frappe.get_doc("MCX Change Request", change_name)
	if change.status == "Draft":
		previous_user = frappe.session.user
		try:
			frappe.set_user("mcx.trading.agent@example.test")
			request_change_approval(change.name, "Demo risk and rollback plans are ready for review.")
		finally:
			frappe.set_user(previous_user)
		change.reload()
	if change.status == "Pending Approval":
		decide_change_request(change.name, "Approved", "Demo failover plan and impact were reviewed.")
	return problem_created, change_created


def seed_teams_and_agents():
	team_users: dict[str, list[str]] = {team: [] for team in TEAMS}

	for agent in AGENTS:
		ensure_user(agent["email"], agent["full_name"])
		ensure_agent(agent["email"], agent["full_name"])
		if agent["team"] in team_users:
			team_users[agent["team"]].append(agent["email"])

	for team in TEAMS:
		users = team_users.get(team, [])
		if users:
			ensure_team(team, users)


def seed_customers():
	for row in CUSTOMERS:
		name = row["customer_name"]
		if frappe.db.exists("HD Customer", name):
			frappe.db.set_value("HD Customer", name, "domain", row["domain"])
			continue
		doc = frappe.get_doc(
			{
				"doctype": "HD Customer",
				"customer_name": name,
				"domain": row["domain"],
			}
		)
		doc.insert(ignore_permissions=True)


def seed_contacts():
	for row in CONTACTS:
		email = row["email"]
		existing = frappe.db.get_value("Contact", {"email_id": email}, "name")
		if existing:
			_ensure_contact_customer_link(existing, row["customer"])
			continue

		doc = frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": row["first_name"],
				"last_name": row["last_name"],
				"email_id": email,
			}
		)
		doc.insert(ignore_permissions=True)
		_ensure_contact_customer_link(doc.name, row["customer"])


def _ensure_contact_customer_link(contact_name: str, customer_name: str):
	if not frappe.db.exists("HD Customer", customer_name):
		return
	contact = frappe.get_doc("Contact", contact_name)
	if any(link.link_name == customer_name for link in contact.links):
		return
	contact.append("links", {"link_doctype": "HD Customer", "link_name": customer_name})
	contact.save(ignore_permissions=True)


def seed_knowledge_base():
	category_map: dict[str, str] = {}

	for cat in ARTICLE_CATEGORIES:
		existing = frappe.db.get_value("HD Article Category", {"category_name": cat["category_name"]}, "name")
		if existing:
			category_map[cat["category_name"]] = existing
			continue
		doc = frappe.get_doc(
			{
				"doctype": "HD Article Category",
				"category_name": cat["category_name"],
				"description": cat.get("description"),
			}
		)
		doc.insert(ignore_permissions=True)
		category_map[cat["category_name"]] = doc.name

	for article in ARTICLES:
		if frappe.db.exists("HD Article", {"title": article["title"]}):
			continue
		frappe.get_doc(
			{
				"doctype": "HD Article",
				"title": article["title"],
				"category": category_map[article["category"]],
				"status": article["status"],
				"content": article["content"].strip(),
			}
		).insert(ignore_permissions=True)


def seed_demo_tickets() -> int:
	"""Create any missing synthetic tickets and leave existing records in place."""
	created = 0
	for row in DEMO_TICKETS:
		if frappe.db.exists("HD Ticket", {"subject": row["subject"], "raised_by": row["contact_email"]}):
			continue
		contact = frappe.db.get_value("Contact", {"email_id": row["contact_email"]}, "name")
		ticket = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": row["subject"],
				"description": row["description"],
				"priority": row["priority"],
				"ticket_type": row["ticket_type"],
				"sub_issue_type": row.get("sub_issue_type"),
				"agent_group": row["agent_group"],
				"customer": row["customer"],
				"contact": contact,
				"raised_by": row["contact_email"],
				# Keep creation and assignment in the native Open lifecycle, then
				# seed historical terminal states after all related updates.
				"status": "Open",
			}
		)
		ticket.insert(ignore_permissions=True)

		updates = {}
		if row.get("first_responded_hours_ago"):
			responded_at = add_to_date(now_datetime(), hours=-row["first_responded_hours_ago"], as_datetime=True)
			updates["first_responded_on"] = responded_at
		if row.get("resolved_hours_ago"):
			resolved_at = add_to_date(now_datetime(), hours=-row["resolved_hours_ago"], as_datetime=True)
			updates["resolution_date"] = resolved_at
			if "first_responded_on" not in updates:
				updates["first_responded_on"] = add_to_date(resolved_at, hours=-2, as_datetime=True)

		if updates:
			ticket = frappe.get_doc("HD Ticket", ticket.name)
			for field, value in updates.items():
				ticket.set(field, value)
			ticket.save(ignore_permissions=True)

		if row.get("assign_to") and frappe.db.exists("HD Agent", row["assign_to"]):
			assign_to({"assign_to": [row["assign_to"]], "doctype": "HD Ticket", "name": ticket.name})

		if row["status"] != "Open":
			frappe.db.set_value(
				"HD Ticket",
				ticket.name,
				"status",
				row["status"],
				update_modified=False,
			)

		created += 1

	return created
