# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from helpdesk.utils import agent_only

from mcx_helpdesk.mcx_helpdesk.lifecycle_approval import (
	decide_ticket_action,
	request_ticket_action,
)
from mcx_helpdesk.mcx_helpdesk.ticket_status import reopen_ticket


@frappe.whitelist(methods=["POST"])
@agent_only
def apply_status(ticket_name: str, status: str, reason: str) -> dict:
	"""Reopen a resolved ticket using the native Helpdesk reopen status."""
	return reopen_ticket(ticket_name, status, reason)


@frappe.whitelist(methods=["POST"])
@agent_only
def request_action(
	ticket_name: str,
	action: str,
	reason: str,
	target_status: str | None = None,
	target_user: str | None = None,
) -> dict:
	return request_ticket_action(ticket_name, action, reason, target_status, target_user)


@frappe.whitelist(methods=["POST"])
def decide_approval(approval_name: str, decision: str, decision_reason: str = "") -> dict:
	return decide_ticket_action(approval_name, decision, decision_reason)
