"""Role-scoped demo steps and non-destructive showcase reset."""

import json
from urllib.parse import quote

import frappe
from frappe import _

from mcx_helpdesk.api.role_hub import INTERNAL_ROLES
from mcx_helpdesk.mcx_helpdesk.ai_assist import is_ai_enabled
from mcx_helpdesk.showcase_config import showcase_enabled
from mcx_helpdesk.setup.showcase import ISSUE, MEMBER, PREFIX, _ticket, address, stage_governance_scenarios

RUN_KEY = "mcx_showcase_active_run"
TICKET_LABELS = {
	"ai": "Practice terminal access",
	"approval": "Close request awaiting supervisor",
	"archive": "Archived settlement query",
	"hold": "Retained evidence under legal hold",
	"open": "Order rejection needs investigation",
}


def _current():
	raw = frappe.db.get_default(RUN_KEY)
	if raw:
		return json.loads(raw)
	return {
		"run": "original",
		"tickets": {key: frappe.db.get_value("HD Ticket", {"subject": f"{PREFIX} {label}", "customer": MEMBER}, "name")
			for key, label in TICKET_LABELS.items()},
	}


def _require_site():
	if not showcase_enabled():
		frappe.throw(_("This walkthrough is available on the MCX demo site."), frappe.PermissionError)


def _doc_link(doctype, name):
	if not name:
		return None
	return f"/app/{frappe.scrub(doctype).replace('_', '-')}/{quote(str(name), safe='')}"


def _ticket_link(name, portal=False, preview=False):
	if not name or (not preview and not frappe.has_permission("HD Ticket", "read", doc=name)):
		return None
	return f"{'/help/my-tickets' if portal else '/helpdesk/tickets'}/{quote(str(name), safe='')}"


def _step(title, description, href):
	return {"title": _(title), "description": _(description), "href": href}


def _agent_step(href: str | None, reply: bool, summary: bool) -> dict:
	if reply and summary:
		return _step("Try AI Assist", "Summarize the ticket, suggest a reply and use it in the editor.", href)
	if reply:
		return _step("Draft a reply", "Choose Suggest reply and review the draft before using it in the editor.", href)
	if summary:
		return _step("Summarize the ticket", "Choose Summarize and review the next steps with the supervisor.", href)
	return _step("Triage the member request", "Review the assignment and SLA deadlines. Draft a response without sending it.", href)


@frappe.whitelist(methods=["GET"])
def walkthrough():
	_require_site()
	roles = set(frappe.get_roles())
	if not roles.intersection(INTERNAL_ROLES):
		frappe.throw(_("This walkthrough requires an internal demo role."), frappe.PermissionError)
	presenter = "System Manager" in roles
	current = _current()
	tickets = current["tickets"]
	approval = frappe.db.get_value("MCX Ticket Approval", {"ticket": tickets["approval"]}, "name") if tickets["approval"] else None
	if approval and not presenter and not frappe.has_permission("MCX Ticket Approval", "read", doc=approval):
		approval = None
	hold = frappe.db.get_value("MCX Legal Hold", {"ticket": tickets["hold"]}, "name") if tickets["hold"] else None
	policy = frappe.db.get_value("MCX Retention Policy", {"ticket_type": ISSUE}, "name")
	member_param = quote(MEMBER, safe="")
	reply = is_ai_enabled("suggest_reply") if presenter or "Agent" in roles else False
	summary = is_ai_enabled("summarize_ticket") if presenter or "Agent" in roles else False
	sections = [
		("Agent", "agent", [
			_agent_step(_ticket_link(tickets["ai"], preview=presenter), reply, summary),
			_step("Explore support reports", "Review SLA, backlog and ticket trends.", "/helpdesk/reports"),
		]),
		("Agent Manager", "supervisor", [
			_step("Review the close request", "Open the pending request and choose a decision.", _doc_link("MCX Ticket Approval", approval)),
			_step("Open Member 360", "Review the sample member’s support conversation.", f"/app/query-report/Member%20360%20History?customer={member_param}"),
		]),
		("Sales User", "sales", [
			_step("Open Sales Workspace", "Select MCX Showcase Brokerage and review the follow-up meeting.", "/app/mcx-sales-workspace"),
			_step("Review the prospect", "Open CRM Leads and look for MCX Showcase Prospect.", "/app/crm-lead"),
		]),
		("Sales Manager", "sales-manager", [
			_step("Review team outcomes", "Open the Sales Workspace and review the agenda summary.", "/app/mcx-sales-workspace"),
			_step("Open the agenda report", "Review end-of-day outcomes by owner.", "/app/query-report/Daily%20Agenda%20and%20EOD%20Status"),
		]),
		("Report Manager", "report-manager", [
			_step("Open Report Builder", "Review report definitions and permissions.", "/app/report"),
			_step("Review scheduled reports", "Show the scheduling form without delivering a report.", "/app/auto-email-report"),
		]),
		("HD Customer", "member", [
			_step("Open the sample ticket", "Show the member’s own request and its status.", _ticket_link(tickets["approval"], portal=True, preview=presenter)),
		]),
		("HD Customer Manager", "member-manager", [
			_step("Open the organization ticket", "Show access to a ticket submitted by the sample member.", _ticket_link(tickets["approval"], portal=True, preview=presenter)),
		]),
		("System Manager", None, [
			_step("Inspect the archive", "Review the protected ticket snapshot and checksum.", _doc_link("MCX Ticket Archive", tickets["archive"])),
			_step("Review the active hold", "Inspect the reason and the release controls.", _doc_link("MCX Legal Hold", hold)),
			_step("Review the retention policy", "Show the archive age and queue controls.", _doc_link("MCX Retention Policy", policy)),
			_step("Review AI outcomes", "Show recorded classification and draft outcomes.", "/app/query-report/AI%20Effectiveness")
			if reply or summary or (presenter and is_ai_enabled("classify_on_create"))
			else _step("Configure AI Assist", "AI is optional. Configure the provider and enable the features you want to demonstrate.", "/app/mcx-ai-settings"),
		]),
	]
	readiness = []
	if presenter:
		readiness = [
			{"label": _("Pending approval"), "ready": bool(approval and frappe.db.get_value("MCX Ticket Approval", approval, "status") == "Pending")},
			{"label": _("Archive snapshot"), "ready": bool(tickets["archive"] and frappe.db.exists("MCX Ticket Archive", tickets["archive"]))},
			{"label": _("Active legal hold"), "ready": bool(hold and frappe.db.get_value("MCX Legal Hold", hold, "active"))},
		]
	return {"run": current["run"], "readiness": readiness, "impersonating": bool(frappe.session.data.get("impersonated_by")),
		"can_reset": presenter and bool(policy), "sections": [
		{"role": _(role), "account": address(person) if presenter and person else None, "steps": steps,
			"can_switch": _can_switch(person) if presenter and person else False}
		for role, person, steps in sections if presenter or role in roles
	]}


def _can_switch(person):
	if not person or frappe.session.data.get("impersonated_by"):
		return False
	user = address(person)
	if user == frappe.session.user:
		return False
	if not frappe.db.get_value("User", user, "enabled"):
		return False
	return frappe.has_permission("User", "impersonate", doc=user)


@frappe.whitelist(methods=["POST"])
def reset_run(expected_run: str):
	"""Create fresh synthetic records while retaining previous decisions and evidence."""
	_require_site()
	frappe.only_for("System Manager")
	policy_name = frappe.db.get_value("MCX Retention Policy", {"ticket_type": ISSUE, "policy_reference": PREFIX}, "name", for_update=True)
	if not policy_name:
		frappe.throw(_("The showcase retention policy could not be found."))
	current = _current()
	if expected_run != current["run"]:
		return {"run": current["run"], "created": False}
	policy = frappe.get_doc("MCX Retention Policy", policy_name)
	policy.check_permission("write")
	if not policy.enabled:
		frappe.throw(_("Enable the showcase retention policy before starting a fresh run."))
	customer = frappe.get_doc("HD Customer", MEMBER)
	run = frappe.generate_hash(length=8)
	frappe.flags.initial_sync = True
	frappe.flags.mute_emails = True
	# Helpdesk requires an agent identity to file for another contact. The
	# identity and customer here are fixed to the synthetic showcase records.
	presenter = frappe.session.user
	try:
		frappe.set_user(address("agent"))
		tickets = {
			key: _ticket(f"{TICKET_LABELS[key]} · {run}", description, customer.name, customer.primary_contact)
			for key, description in (
				("approval", "Synthetic settlement callback completed. Review the close request."),
				("archive", "Synthetic settlement query resolved. Review its retained snapshot."),
				("hold", "Synthetic order dispute under review. Preserve the conversation."),
			)
		}
		stage_governance_scenarios(tickets, policy, archive_age=policy.archive_after_days + 1)
	finally:
		frappe.set_user(presenter)
	if not frappe.db.exists("MCX Ticket Archive", tickets["archive"].name):
		frappe.throw(_("The showcase archive could not be created. Check the policy’s archive age."))
	frappe.db.set_default(RUN_KEY, json.dumps({"run": run, "tickets": {
		**current["tickets"], **{key: doc.name for key, doc in tickets.items()},
	}}))
	return {"run": run, "created": True}
