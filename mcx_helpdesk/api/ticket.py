# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Override of helpdesk.helpdesk.doctype.hd_ticket.api.get_one.

Strips internal-only fields (agent comments, full activity log) from the
API response when the request comes from the customer portal, preventing
data leakage through the raw API payload.
"""

from __future__ import annotations

import frappe
from frappe import _
from helpdesk.helpdesk.doctype.hd_ticket.api import get_one as _base_get_one
from helpdesk.utils import is_agent

from mcx_helpdesk.mcx_helpdesk.child_tickets import get_children


@frappe.whitelist(methods=["GET", "POST"])
def get_one(name: str, is_customer_portal: bool = False):
	if not isinstance(name, str) or not name:
		frappe.throw(_("Invalid ticket name"), frappe.ValidationError)

	result = _base_get_one(name=name)

	if is_customer_portal:
		# HD Ticket Comments are internal agent notes — never expose to customers.
		result.pop("comments", None)
		# The activity log (history) contains internal entries such as escalation
		# details, reassignment trails, and agent workflow notes.
		result.pop("history", None)
		# View logs (who opened the ticket and when) are internal audit data.
		result.pop("views", None)

	if is_agent():
		result["children"] = get_children(name)
	else:
		result.pop("parent_ticket", None)
		result.pop("children", None)
		result.pop("mcx_status_reason", None)
		result.pop("mcx_office_tier", None)

	return result
