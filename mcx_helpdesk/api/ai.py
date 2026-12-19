# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Desk API for AI-assisted resolution."""

from __future__ import annotations

from secrets import token_urlsafe

import frappe
from helpdesk.utils import agent_only

from mcx_helpdesk.mcx_helpdesk.telemetry import record_ai
from mcx_helpdesk.mcx_helpdesk.ai_assist import is_ai_enabled, suggest_reply, summarize_ticket


@frappe.whitelist()
@agent_only
def get_ai_status() -> dict:
	return {
		"enabled": is_ai_enabled(),
		"suggest_reply": is_ai_enabled("suggest_reply"),
		"summarize_ticket": is_ai_enabled("summarize_ticket"),
	}


@frappe.whitelist(methods=["POST"])
@agent_only
def get_suggested_reply(ticket_id: str) -> dict:
	frappe.has_permission("HD Ticket", doc=ticket_id, throw=True)
	result = suggest_reply(ticket_id)
	if result.get("reply"):
		suggestion_id = token_urlsafe(24)
		record_ai(ticket_id, "Reply Generated", suggestion_id)
		result["suggestion_id"] = suggestion_id
	return result


@frappe.whitelist(methods=["POST"])
@agent_only
def mark_reply_inserted(ticket_id: str, suggestion_id: str):
	frappe.has_permission("HD Ticket", "write", doc=ticket_id, throw=True)
	row = frappe.db.get_value("MCX AI Outcome", {
		"ticket": ticket_id, "suggestion_id": suggestion_id, "actor": frappe.session.user,
		"kind": "Reply Generated",
	}, ["name", "inserted"], as_dict=True, for_update=True)
	if not row:
		frappe.throw(frappe._("Suggestion unavailable."), frappe.PermissionError)
	if not row.inserted:
		frappe.db.set_value("MCX AI Outcome", row.name, "inserted", 1)


@frappe.whitelist(methods=["POST"])
@agent_only
def get_ticket_summary(ticket_id: str) -> dict:
	frappe.has_permission("HD Ticket", doc=ticket_id, throw=True)
	result = summarize_ticket(ticket_id)
	record_ai(ticket_id, "Summary Generated")
	return result


@frappe.whitelist(methods=["POST"])
def test_provider_connection() -> dict:
	"""Probe the configured provider without sending any site content."""
	frappe.only_for("System Manager")
	frappe.has_permission("MCX AI Settings", "write", throw=True)
	from mcx_helpdesk.mcx_helpdesk.ai_assist import _chat_completion

	settings = frappe.get_single("MCX AI Settings")
	if not settings.get_password("api_key", raise_exception=False):
		frappe.throw(frappe._("Save a provider credential before running the connection test."))
	if not _chat_completion("Reply with the word OK.", system="Synthetic connectivity test."):
		frappe.throw(frappe._("The configured AI provider did not return a response. Check the endpoint, model and credential."))
	return {"connected": True}
