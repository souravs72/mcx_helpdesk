# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Permission-checked actions for MCX Problem and Change records."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import now_datetime
from helpdesk.utils import is_agent, is_agent_manager

MAX_REASON_LENGTH = 1000


@frappe.whitelist(methods=["GET"])
def get_problem_sla_evidence(problem_name: str) -> list[dict]:
	"""Return native SLA milestones for the incidents linked to a problem."""
	problem = frappe.get_doc("MCX Problem", problem_name)
	problem.check_permission("read")
	evidence = []
	for row in problem.linked_incidents:
		ticket = frappe.get_doc("HD Ticket", row.incident)
		ticket.check_permission("read")
		evidence.append(
			{
				"ticket": ticket.name,
				"sla": ticket.sla,
				"agreement_status": ticket.agreement_status,
				"first_responded_on": ticket.first_responded_on,
				"resolution_by": ticket.resolution_by,
				"resolution_date": ticket.resolution_date,
			}
		)
	return evidence


@frappe.whitelist(methods=["POST"])
def request_change_approval(change_name: str, reason: str) -> dict:
	"""Submit a complete draft change for independent approval."""
	_ensure_agent()
	cleaned_reason = _clean_reason(reason)
	change = frappe.get_doc("MCX Change Request", change_name, for_update=True)
	change.check_permission("write")
	if change.status != "Draft":
		frappe.throw(_("Only draft change requests can be submitted."))
	if not change.affected_tickets:
		frappe.throw(_("Link at least one affected ticket before requesting approval."))
	change.status = "Pending Approval"
	change.requested_by = frappe.session.user
	change.requested_on = now_datetime()
	change.request_reason = cleaned_reason
	change.flags.mcx_change_api = True
	change.save()
	return {"change": change.name, "status": change.status}


@frappe.whitelist(methods=["POST"])
def decide_change_request(change_name: str, decision: str, decision_reason: str) -> dict:
	"""Approve or reject a submitted change as an independent manager."""
	if not (is_agent_manager() or "System Manager" in frappe.get_roles()):
		frappe.throw(_("Only an Agent Manager may decide a change request."), frappe.PermissionError)
	if decision not in {"Approved", "Rejected"}:
		frappe.throw(_("Choose Approved or Rejected."))
	cleaned_reason = _clean_reason(decision_reason)
	change = frappe.get_doc("MCX Change Request", change_name, for_update=True)
	change.check_permission("write")
	if change.status != "Pending Approval":
		frappe.throw(_("Only pending change requests can be decided."))
	if change.requested_by == frappe.session.user:
		frappe.throw(_("The requester cannot decide their own change."), frappe.PermissionError)
	change.status = decision
	change.decided_by = frappe.session.user
	change.decided_on = now_datetime()
	change.decision_reason = cleaned_reason
	change.flags.mcx_change_api = True
	change.save()
	return {"change": change.name, "status": change.status}


@frappe.whitelist(methods=["POST"])
def complete_change_request(change_name: str, outcome: str) -> dict:
	"""Record implementation outcome for an approved change."""
	if not (is_agent_manager() or "System Manager" in frappe.get_roles()):
		frappe.throw(_("Only an Agent Manager may complete an approved change."), frappe.PermissionError)
	outcome = _clean_reason(outcome)
	change = frappe.get_doc("MCX Change Request", change_name, for_update=True)
	change.check_permission("write")
	if change.status != "Approved":
		frappe.throw(_("Only approved change requests can be completed."))
	change.status = "Implemented"
	change.implemented_on = now_datetime()
	change.implementation_outcome = outcome
	change.flags.mcx_change_api = True
	change.save()
	return {"change": change.name, "status": change.status}


def _ensure_agent():
	if not (is_agent() or is_agent_manager() or "System Manager" in frappe.get_roles()):
		frappe.throw(_("Only Helpdesk agents may manage ITIL records."), frappe.PermissionError)


def _clean_reason(reason: str | None) -> str:
	cleaned = (reason or "").strip()
	if not cleaned or len(cleaned) > MAX_REASON_LENGTH:
		frappe.throw(_("Enter a reason of up to 1,000 characters."))
	return cleaned
