# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Keep the MCX portal compatible with current Helpdesk ticket detail."""

import frappe
from helpdesk.helpdesk.doctype.hd_ticket.api import get_one as get_helpdesk_ticket
from helpdesk.utils import is_admin, is_agent

from mcx_helpdesk.mcx_helpdesk.child_tickets import get_children


@frappe.whitelist(methods=["GET", "POST"])
def get_one(name: str, is_customer_portal: bool = False) -> dict:
	"""Delegate ticket access to Helpdesk and expose child links only to agents."""
	ticket = get_helpdesk_ticket(name=name)
	if not (is_admin() or is_agent()):
		ticket.pop("parent_ticket", None)
		ticket.pop("children", None)
		ticket.pop("mcx_status_reason", None)
		ticket.pop("mcx_office_tier", None)
		return ticket
	ticket["children"] = get_children(name)
	return ticket
