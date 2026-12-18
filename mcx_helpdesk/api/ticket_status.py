# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Agent RPC to revoke or reopen a ticket with a reason."""

from __future__ import annotations

import frappe
from helpdesk.utils import agent_only

from mcx_helpdesk.mcx_helpdesk.ticket_status import apply_status_with_reason


@frappe.whitelist(methods=["POST"])
@agent_only
def apply_status(ticket_name: str, status: str, reason: str) -> dict:
	return apply_status_with_reason(ticket_name, status, reason)
