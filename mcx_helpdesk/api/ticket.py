# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Keep the MCX portal compatible with current Helpdesk ticket detail."""

import frappe
from helpdesk.helpdesk.doctype.hd_ticket.api import get_one as get_helpdesk_ticket


@frappe.whitelist(methods=["GET", "POST"])
def get_one(name: str, is_customer_portal: bool = False) -> dict:
	"""Accept the old client flag and delegate permissions and field selection to Helpdesk."""
	return get_helpdesk_ticket(name=name)
