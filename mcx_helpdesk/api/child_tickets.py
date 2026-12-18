# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Agent RPC for parent/child HD Tickets."""

from __future__ import annotations

import frappe
from helpdesk.utils import agent_only

from mcx_helpdesk.mcx_helpdesk.child_tickets import create_child_ticket, get_children


@frappe.whitelist(methods=["POST"])
@agent_only
def create_child(
	parent_ticket: str,
	subject: str,
	description: str | None = None,
	agent_group: str | None = None,
) -> dict:
	return create_child_ticket(
		parent_ticket=parent_ticket,
		subject=subject,
		description=description,
		agent_group=agent_group,
	)


@frappe.whitelist(methods=["GET", "POST"])
@agent_only
def list_children(parent_ticket: str) -> list[dict]:
	return get_children(parent_ticket)
