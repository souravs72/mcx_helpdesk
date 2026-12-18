"""Persist outcome counts and sanitized channel failures."""

import frappe
from frappe import _

CHANNELS = {"Email", "API", "Phone", "Portal"}
METHOD_PREFIX = "/api/method/"
PORTAL_ENDPOINTS = {
	"helpdesk.helpdesk.doctype.hd_ticket.api.new",
	"helpdesk.api.ticket.create",
}


def record_ai(ticket, kind, suggestion_id=None):
	return frappe.get_doc({
		"doctype": "MCX AI Outcome", "ticket": ticket, "kind": kind,
		"actor": frappe.session.user, "suggestion_id": suggestion_id,
	}).insert(ignore_permissions=True)


def track_classification(doc, method=None):
	if doc.flags.mcx_ai_classified:
		record_ai(doc.name, "Classification Applied")


def track_correction(doc, method=None):
	previous = doc.get_doc_before_save()
	if not previous or not any(doc.has_value_changed(field) for field in ("ticket_type", "agent_group", "sub_issue_type")):
		return
	if frappe.db.exists("MCX AI Outcome", {"ticket": doc.name, "kind": "Classification Applied"}) and not frappe.db.exists(
		"MCX AI Outcome", {"ticket": doc.name, "kind": "Classification Corrected"}
	):
		record_ai(doc.name, "Classification Corrected")


def record_failure(channel, status):
	frappe.get_doc({
		"doctype": "MCX Reporting Evidence", "category": "Incident and Channel",
		"observed_on": frappe.utils.today(), "source": channel,
		"metric": "Intake failure", "reference": status, "outcome": "Failed",
	}).insert(ignore_permissions=True)


def after_request(request, response):
	if request.method != "POST" or response.status_code < 400:
		return
	if frappe.session.user == "Guest" or "mcx_helpdesk" not in frappe.get_installed_apps():
		return
	command = request.path.removeprefix(METHOD_PREFIX) if request.path.startswith(METHOD_PREFIX) else frappe.form_dict.get("cmd")
	if command == "mcx_helpdesk.api.intake.create_ticket":
		channel = frappe.form_dict.get("channel")
		channel = channel if isinstance(channel, str) and channel in {"API", "Phone"} else "API"
	elif (isinstance(command, str) and command in PORTAL_ENDPOINTS) or request.path in {"/api/resource/HD Ticket", "/api/v2/document/HD Ticket"}:
		channel = "Portal" if frappe.db.get_value("User", frappe.session.user, "user_type") == "Website User" else "API"
	else:
		return
	frappe.enqueue(record_failure, queue="short", channel=channel, status=f"HTTP {response.status_code}")


@frappe.whitelist(methods=["POST"])
def report_connector_failure(channel: str, code: str):
	"""Receive a bounded failure category from an authenticated connector."""
	frappe.only_for(("Agent Manager", "System Manager"))
	if channel not in CHANNELS or code not in {"Timeout", "Unavailable", "Rejected", "Invalid payload"}:
		frappe.throw(_("Choose a supported channel and failure category."), frappe.ValidationError)
	record_failure(channel, code)


def record_mail_error(doc, method=None):
	if doc.reference_doctype != "Email Account" or not doc.reference_name:
		return
	if doc.method != "EmailAccount.receive" and not (doc.method or "").startswith(_("Error while connecting to email account {0}").format("")):
		return
	if frappe.db.get_value("Email Account", doc.reference_name, "append_to") == "HD Ticket":
		record_failure("Email", "Mail receiver error")
