# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Five-level SLA escalation measured on the ticket's Helpdesk work calendar."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign_to
from frappe.desk.form.assign_to import clear as clear_assignments
from frappe.utils import cint, flt, get_datetime, getdate, now_datetime

from mcx_helpdesk.constants import PRIORITY_LADDER
from mcx_helpdesk.mcx_helpdesk.business_calendar import business_seconds_between
from mcx_helpdesk.mcx_helpdesk.escalation_rules import next_escalation_level

MAX_ESCALATION_LEVEL = 5


def on_ticket_update(doc, method=None):
	if not doc.has_value_changed("agreement_status"):
		return
	if doc.agreement_status != "Failed":
		reset_escalation_state(doc.name)
	elif doc.status_category == "Open":
		frappe.enqueue(
			"mcx_helpdesk.mcx_helpdesk.escalation.apply_escalation",
			queue="short",
			enqueue_after_commit=True,
			ticket_name=doc.name,
			now=now_datetime(),
		)


def reset_escalation_state(ticket_name: str):
	frappe.db.set_value(
		"HD Ticket",
		ticket_name,
		{
			"mcx_sla_breach_escalated": 0,
			"mcx_escalation_level": 0,
			"mcx_last_escalated_on": None,
		},
		update_modified=False,
	)


def process_sla_breach_escalations(now=None):
	"""Advance due escalations independently so one invalid rule cannot stop the batch."""
	now = get_datetime(now or now_datetime())
	reset_recovered_tickets()
	tickets = frappe.get_all(
		"HD Ticket",
		filters={"agreement_status": "Failed", "status_category": "Open"},
		pluck="name",
	)
	for index, ticket_name in enumerate(tickets):
		savepoint = f"mcx_escalation_{index}"
		frappe.db.savepoint(savepoint)
		try:
			apply_escalation(ticket_name, now=now)
		except Exception:
			frappe.db.rollback(save_point=savepoint)
			frappe.log_error(
				title=f"MCX SLA Escalation Failed: {ticket_name}",
				message=frappe.get_traceback(),
			)


def reset_recovered_tickets():
	rows = frappe.get_all(
		"HD Ticket",
		filters={"mcx_sla_breach_escalated": 1, "agreement_status": ["!=", "Failed"]},
		pluck="name",
	)
	for ticket_name in rows:
		reset_escalation_state(ticket_name)


def process_new_breaches(now=None):
	process_sla_breach_escalations(now=now)


def process_reescalations(now=None):
	process_sla_breach_escalations(now=now)


def apply_escalation(ticket_name: str, now=None) -> bool:
	"""Advance at most one due level, serialized on the ticket row."""
	if getattr(frappe.flags, "mcx_escalating", False):
		return False
	frappe.flags.mcx_escalating = True
	try:
		return _apply_escalation(ticket_name, get_datetime(now or now_datetime()))
	finally:
		frappe.flags.mcx_escalating = False


def _apply_escalation(ticket_name: str, now) -> bool:
	ticket = frappe.get_doc("HD Ticket", ticket_name, for_update=True)
	if ticket.status_category != "Open" or ticket.agreement_status != "Failed":
		return False
	if not _escalation_settings().enabled:
		return False

	level = max(cint(ticket.get("mcx_escalation_level")), 0)
	next_level = next_escalation_level(level, MAX_ESCALATION_LEVEL)
	if next_level is None:
		if not _is_reescalation_due(ticket, now):
			return False
		return _alert_max_level_reached(ticket, now)
	if level and not _is_reescalation_due(ticket, now):
		return False

	target = _get_escalation_target(ticket.agent_group, next_level)
	new_priority = _bump_priority(ticket.priority)
	if new_priority != ticket.priority:
		ticket.db_set("priority", new_priority, update_modified=False)
	_reassign_ticket(ticket.name, target["email"])

	ticket.db_set(
		{
			"mcx_escalation_level": next_level,
			"mcx_last_escalated_on": now,
			"mcx_sla_breach_escalated": 1,
		},
		update_modified=False,
	)
	changes = [f"priority raised to {new_priority}", f"assigned to {target['full_name']}"]
	_log_escalation(ticket, target, next_level, changes)
	_queue_escalation_emails(ticket.name, target, next_level, changes)
	return True


def _configured_reescalation_hours(settings) -> float:
	value = settings.get("reescalate_after_business_hours")
	if value is None or value == "" or value == 0:
		value = settings.get("reescalate_after_hours")
	interval = 4 if value is None or value == "" else flt(value)
	if interval <= 0 or interval > 168:
		frappe.throw(_("Re-escalation interval must be greater than zero and at most 168 business hours."))
	return interval


def _is_reescalation_due(ticket, now) -> bool:
	last_escalated = ticket.get("mcx_last_escalated_on")
	if not last_escalated:
		ticket.db_set("mcx_last_escalated_on", now, update_modified=False)
		return False
	interval_hours = _configured_reescalation_hours(_escalation_settings())
	return _elapsed_business_hours(ticket, last_escalated, now) >= interval_hours


def _elapsed_business_hours(ticket, start, end) -> float:
	if not ticket.sla:
		frappe.throw(_("Assign a Helpdesk Service Level Agreement before re-escalating this ticket."))
	sla = frappe.get_cached_doc("HD Service Level Agreement", ticket.sla)
	working_hours = {}
	for row in sla.support_and_resolution:
		intervals = []
		if row.break_start and row.break_end:
			intervals.extend(((row.start_time, row.break_start), (row.break_end, row.end_time)))
		else:
			intervals.append((row.start_time, row.end_time))
		working_hours[row.workday] = intervals
	holidays = {getdate(day) for day in sla.get_holidays()}
	seconds = business_seconds_between(
		get_datetime(start), get_datetime(end), working_hours, holidays
	)
	return seconds / 3600


def _escalation_settings():
	return frappe.get_cached_doc("MCX Escalation Settings")


def _get_escalation_target(team: str | None, level: int) -> dict:
	settings = _escalation_settings()
	labels = {1: "L1", 2: "L2", 3: "L3", 4: "L4", 5: "L5"}
	label = labels.get(level)
	if not label:
		frappe.throw(_("Escalation level must be between L1 and L5."))

	if level <= 2:
		rule = next((row for row in settings.escalation_rules if row.team == (team or "")), None)
		if not rule:
			frappe.throw(_("Configure an escalation rule for department {0}.").format(team or _("Unassigned")))
		user = rule.l1_user if level == 1 else rule.l2_user
	elif level == 3:
		user = settings.country_head_user
	elif level == 4:
		user = settings.l4_user
	else:
		user = settings.l5_user

	if not user or not frappe.db.exists("User", {"name": user, "enabled": 1}):
		frappe.throw(_("Configure an enabled user for {0} in MCX Escalation Settings.").format(label))
	if not frappe.db.exists("HD Agent", {"user": user, "is_active": 1}):
		frappe.throw(_("The {0} escalation user must have an active Helpdesk agent record.").format(label))
	return {
		"email": user,
		"full_name": frappe.db.get_value("User", user, "full_name") or user,
		"level": label,
	}


def _max_escalation_level() -> int:
	return MAX_ESCALATION_LEVEL


def _bump_priority(current: str | None) -> str:
	if not current or current not in PRIORITY_LADDER:
		return "High"
	index = PRIORITY_LADDER.index(current)
	return PRIORITY_LADDER[min(index + 1, len(PRIORITY_LADDER) - 1)]


def _reassign_ticket(ticket_name: str, agent_email: str):
	if not frappe.db.exists("HD Agent", {"user": agent_email, "is_active": 1}):
		frappe.throw(_("The configured escalation user must have an active Helpdesk agent record."))
	clear_assignments("HD Ticket", ticket_name)
	assign_to({"assign_to": [agent_email], "doctype": "HD Ticket", "name": ticket_name})


def _log_escalation(ticket, target: dict, level: int, changes: list[str]):
	detail = ", ".join(changes) if changes else _("no field changes")
	ticket.add_comment(
		"Info",
		_("SLA breach escalation to {0}: {1}").format(target["level"], detail),
	)


def _queue_escalation_emails(ticket_name: str, target: dict, level: int, changes: list[str]):
	frappe.enqueue(
		"mcx_helpdesk.mcx_helpdesk.escalation.send_escalation_emails",
		queue="short",
		ticket_name=ticket_name,
		target=target,
		level=level,
		changes=changes,
		enqueue_after_commit=True,
	)


def send_escalation_emails(ticket_name: str, target: dict, level: int, changes: list[str]):
	"""Enqueue target: send internal + customer emails after reloading the doc."""
	doc = frappe.get_doc("HD Ticket", ticket_name)
	_send_escalation_email(doc, target, level, changes)
	_send_customer_notification_email(doc, target, level)


# Backward-compat alias: jobs enqueued before the rename still reference the old path.
send_escalation_email = send_escalation_emails


def _send_escalation_email(doc, target: dict, level: int, changes: list[str]):
	"""Internal escalation email to the assigned L1-L5 target."""
	subject = f"[SLA Breach] Ticket #{doc.name} escalated to {target['level']}"
	message = f"""
<p>Ticket <strong>{doc.name}</strong> has breached its SLA and has been escalated.</p>
<ul>
<li><strong>Subject:</strong> {frappe.utils.escape_html(doc.subject or "")}</li>
<li><strong>Department:</strong> {frappe.utils.escape_html(doc.agent_group or "—")}</li>
<li><strong>Priority:</strong> {frappe.utils.escape_html(doc.priority or "—")}</li>
<li><strong>SLA Status:</strong> Failed</li>
<li><strong>Escalation Level:</strong> {level} ({target['level']})</li>
</ul>
<p>{frappe.utils.escape_html(", ".join(changes))}</p>
<p>Please review and action this ticket promptly.</p>
"""
	try:
		frappe.sendmail(
			recipients=[target["email"]],
			subject=subject,
			message=message,
			reference_doctype="HD Ticket",
			reference_name=doc.name,
		)
	except Exception:
		frappe.log_error(title="MCX Escalation Email Failed", message=frappe.get_traceback())


def _send_customer_notification_email(doc, target: dict, level: int):
	"""Customer-facing update at each escalation step — no internal L-level jargon."""
	if not doc.raised_by:
		return

	contact_name = frappe.db.get_value("Contact", doc.get("contact"), "first_name") if doc.get("contact") else None
	contact_name = frappe.utils.escape_html(contact_name or "Customer")
	subject = f"Update on your ticket #{doc.name} — Being handled by senior team"
	message = f"""
<p>Dear {contact_name},</p>
<p>We wanted to keep you informed about your support request <strong>#{doc.name}</strong>
&mdash; &ldquo;{frappe.utils.escape_html(doc.subject or "")}&rdquo;.</p>
<p>Your ticket has been escalated to a senior team member who will be giving it priority
attention. We sincerely apologise for the delay and assure you we are actively working
to resolve your issue as soon as possible.</p>
<ul>
<li><strong>Ticket ID:</strong> {doc.name}</li>
<li><strong>Department:</strong> {frappe.utils.escape_html(doc.agent_group or "—")}</li>
<li><strong>Priority:</strong> {frappe.utils.escape_html(doc.priority or "—")}</li>
</ul>
<p>You do not need to take any action. We will update you as soon as the issue is
resolved. If you have additional information to share, please reply to this email or
add a comment on your ticket.</p>
<p>Thank you for your patience.</p>
"""
	try:
		frappe.sendmail(
			recipients=[doc.raised_by],
			subject=subject,
			message=message,
			reference_doctype="HD Ticket",
			reference_name=doc.name,
		)
	except Exception:
		frappe.log_error(
			title="MCX Customer Escalation Email Failed", message=frappe.get_traceback()
		)



def _alert_max_level_reached(ticket, now) -> bool:
	"""Send a throttled Level 5 notice and move its retry time transactionally."""
	settings = _escalation_settings()
	recipients = []
	for user in (settings.l5_user, settings.country_head_user, settings.deputy_country_head_user):
		if user and user not in recipients and frappe.db.exists("User", {"name": user, "enabled": 1}):
			recipients.append(user)
	if not recipients:
		frappe.throw(_("Configure an enabled L5 user before issuing maximum-level alerts."))

	reescalate_hours = _configured_reescalation_hours(settings)
	subject = f"[CRITICAL] Ticket #{ticket.name} — unresolved at Level 5"
	message = f"""
<p>Ticket <strong>{ticket.name}</strong> remains unresolved at the maximum escalation level (L5).</p>
<ul>
<li><strong>Subject:</strong> {frappe.utils.escape_html(ticket.subject or "—")}</li>
<li><strong>Department:</strong> {frappe.utils.escape_html(ticket.agent_group or "—")}</li>
<li><strong>Priority:</strong> {frappe.utils.escape_html(ticket.priority or "—")}</li>
<li><strong>SLA Status:</strong> Failed</li>
<li><strong>Escalation Level:</strong> L5 (Maximum)</li>
</ul>
<p>This alert repeats after {reescalate_hours:g} working hours while the ticket remains unresolved.</p>
"""
	frappe.sendmail(
		recipients=recipients,
		subject=subject,
		message=message,
		reference_doctype="HD Ticket",
		reference_name=ticket.name,
	)
	ticket.db_set("mcx_last_escalated_on", now, update_modified=False)
	ticket.add_comment("Info", _("SLA breach remains unresolved at maximum escalation level L5."))
	if ticket.raised_by:
		_send_customer_notification_email(ticket, {"level": "L5"}, MAX_ESCALATION_LEVEL)
	return True
