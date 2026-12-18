# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from helpdesk.utils import agent_only

from mcx_helpdesk.mcx_helpdesk.ticket_status import reopen_ticket


@frappe.whitelist(methods=["POST"])
@agent_only
def apply_status(ticket_name: str, status: str, reason: str) -> dict:
	return reopen_ticket(ticket_name, status, reason)
