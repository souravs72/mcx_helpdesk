# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Email/tag keyword classifier — rules loaded from MCX Classification Rule (desk)."""

from __future__ import annotations

import re
from email.utils import parseaddr

import frappe
from frappe import _
from frappe.utils import escape_html

from mcx_helpdesk.mcx_helpdesk.classification_rules import match_ticket_routing_rule

# Subject/body tags — aliases in parentheses
TAG_RE = re.compile(
	r"\[(TEAM|DEPT|TYPE|SUB|CUSTOMER|CUST|ASSIGNEE|ASSIGN):([^\]]+)\]",
	re.IGNORECASE,
)

SYSTEM_SENDER_RE = re.compile(
	r"mailer-daemon|mail-daemon|postmaster|noreply|no-reply|donotreply",
	re.IGNORECASE,
)


def _apply_ticket_tier(doc):
	doc.mcx_office_tier = (
		frappe.get_cached_value("HD Ticket Type", doc.ticket_type, "mcx_office_tier")
		if doc.ticket_type
		else None
	)


def classify_ticket(doc, _method=None):
	"""Auto-set sidebar fields from email subject/body tags or keyword rules."""
	if doc.doctype != "HD Ticket" or doc.get("parent_ticket"):
		return
	if not doc.is_new():
		if doc.has_value_changed("ticket_type"):
			if doc.sub_issue_type and not _resolve_sub_issue(doc.sub_issue_type, doc.ticket_type):
				doc.sub_issue_type = None
			_apply_ticket_tier(doc)
			doc.set_sla()
		return
	if doc.get("parent_ticket"):
		return
	if not doc.get("subject") and not doc.get("description"):
		return
	if _is_system_sender(doc.get("raised_by")) and not _has_classification_tags(doc):
		return

	if not _has_classification_tags(doc) and _apply_ai_classification(doc):
		_apply_ticket_tier(doc)
		doc.flags.mcx_record_routing = True
		doc.set_sla()
		return

	subject = doc.subject or ""
	tag_source = _tag_source_text(subject, doc.description or "")
	text = _classification_text(subject, doc.description or "")

	team = None
	issue_type = None
	sub_issue = None

	for tag, value in TAG_RE.findall(tag_source):
		tag = tag.upper()
		value = value.strip()
		if tag in ("TEAM", "DEPT"):
			team = _resolve_team(value) or team
		elif tag == "TYPE":
			issue_type = _resolve_issue_type(value) or issue_type
		elif tag == "SUB":
			sub_issue = _resolve_sub_issue(value, issue_type) or sub_issue

	if not issue_type or not team or not sub_issue:
		rule = match_ticket_routing_rule(text)
		if rule:
			issue_type = issue_type or rule.get("issue_type")
			team = team or rule.get("department")
			sub_issue = sub_issue or rule.get("sub_issue_type")
			if rule.get("set_priority"):
				doc.flags.mcx_rule_priority = rule["set_priority"]

	if issue_type and not team:
		team = _default_department_for_issue_type(issue_type)

	if team and not issue_type:
		issue_type = _first_issue_type_for_department(team)

	if issue_type:
		doc.ticket_type = issue_type
	if team:
		doc.agent_group = team
	if sub_issue:
		resolved_sub = _resolve_sub_issue(sub_issue, doc.ticket_type)
		if resolved_sub:
			doc.sub_issue_type = resolved_sub

	if doc.ticket_type:
		doc.priority = (
			doc.flags.get("mcx_rule_priority") or _priority_for_issue_type(doc.ticket_type) or doc.priority
		)

	_apply_ticket_tier(doc)
	if team or issue_type or doc.mcx_office_tier or doc.flags.get("mcx_rule_priority"):
		doc.flags.mcx_record_routing = True
		doc.set_sla()

	if TAG_RE.search(tag_source):
		doc.subject = _clean_subject(subject, tag_source)


def record_routing(doc, _method=None):
	new = bool(doc.flags.in_insert and doc.flags.get("mcx_record_routing"))
	fields = ("agent_group", "ticket_type", "sub_issue_type", "mcx_office_tier")
	override = doc.get_doc_before_save() and any(doc.has_value_changed(field) for field in fields)
	if not (new or override):
		return
	values = [escape_html(str(doc.get(field) or _("Unspecified"))) for field in fields]
	summary = _("Routing override") if override else _("Routing decision")
	details = _("Department: {0}. Issue: {1}. Sub-issue: {2}. Office: {3}.").format(*values)
	doc.add_comment("Info", f"{summary}. {details}")


def maybe_send_portal_acknowledgement(doc, _method=None):
	# Base helpdesk skips ack for portal tickets; send an SLA-aware one instead.
	if (
		doc.via_customer_portal
		and doc.raised_by
		and not frappe.flags.initial_sync
		and frappe.db.get_single_value("HD Settings", "send_acknowledgement_email")
	):
		_send_portal_acknowledgement(doc)


def _send_portal_acknowledgement(doc):
	from frappe.utils import format_datetime

	sla_lines = []
	if doc.response_by:
		sla_lines.append(f"<li><strong>First response by:</strong> {format_datetime(doc.response_by)}</li>")
	if doc.resolution_by:
		sla_lines.append(f"<li><strong>Resolution target:</strong> {format_datetime(doc.resolution_by)}</li>")

	sla_block = (
		f"<p>Our service commitments for this ticket:</p><ul>{''.join(sla_lines)}</ul>" if sla_lines else ""
	)

	message = f"""
<p>Dear Customer,</p>
<p>Thank you for contacting MCX Support. We have received your request and created ticket
<strong>#{frappe.utils.escape_html(doc.name)}</strong>.</p>
<ul>
<li><strong>Subject:</strong> {frappe.utils.escape_html(doc.subject or "")}</li>
</ul>
{sla_block}
<p>Our team will be in touch shortly. You can track your ticket status at any time through the
support portal.</p>
"""
	try:
		frappe.sendmail(
			recipients=[doc.raised_by],
			subject=f"Ticket #{doc.name}: We've received your request",
			message=message,
			reference_doctype="HD Ticket",
			reference_name=doc.name,
			email_headers={"X-Auto-Generated": "mcx-hd-acknowledgement"},
		)
	except Exception:
		frappe.log_error(title="MCX Portal Ack Email Failed", message=frappe.get_traceback())


def _has_classification_tags(doc) -> bool:
	tag_source = _tag_source_text(doc.subject or "", doc.description or "")
	return bool(TAG_RE.search(tag_source))


def _is_system_sender(raised_by: str | None) -> bool:
	if not raised_by:
		return False
	email = parseaddr(raised_by)[1] or raised_by
	return bool(SYSTEM_SENDER_RE.search(email))


def _classification_text(subject: str, description: str) -> str:
	plain = frappe.utils.strip_html(description or "")
	return f"{subject} {plain}".lower()


def _tag_source_text(subject, description):
	"""Collect tags from subject and the first non-empty line of the email body."""
	parts = [subject or ""]
	if description:
		plain = frappe.utils.strip_html(description)
		for line in plain.splitlines():
			line = line.strip()
			if line:
				parts.append(line)
				break
	return " ".join(parts)


def _default_department_for_issue_type(issue_type: str) -> str | None:
	return frappe.db.get_value("HD Ticket Type", issue_type, "default_department")


def _first_issue_type_for_department(team: str) -> str | None:
	types = frappe.get_all(
		"HD Ticket Type",
		filters={"default_department": team, "disabled": 0},
		pluck="name",
		limit=1,
		order_by="name asc",
	)
	return types[0] if types else None


def _priority_for_issue_type(issue_type: str) -> str | None:
	return frappe.db.get_value("HD Ticket Type", issue_type, "priority")


def _resolve_issue_type(value):
	value = (value or "").strip()
	if not value:
		return None
	if frappe.db.exists("HD Ticket Type", value):
		return value
	matches = frappe.get_all(
		"HD Ticket Type",
		filters={"name": ["like", f"%{value}%"]},
		pluck="name",
		limit=1,
	)
	return matches[0] if matches else None


def _resolve_team(value):
	value = (value or "").strip()
	if not value:
		return None
	for team in frappe.get_all("HD Team", pluck="name"):
		if team.lower() == value.lower():
			return team
	return None


def _resolve_sub_issue(value, issue_type=None):
	value = (value or "").strip()
	if not value:
		return None
	filters = {"issue_type": issue_type} if issue_type else {}
	return frappe.db.get_value(
		"HD Sub Issue Type", {**filters, "name": value}, "name"
	) or frappe.db.get_value("HD Sub Issue Type", {**filters, "sub_issue_name": value}, "name")


def _clean_subject(subject, tag_source):
	if not subject:
		return subject
	cleaned = TAG_RE.sub("", subject).strip()
	cleaned = re.sub(r"\s+", " ", cleaned)
	return cleaned or subject


def _apply_ai_classification(doc) -> bool:
	"""Use AI classifier when enabled. Returns True if fields were set."""
	try:
		from mcx_helpdesk.mcx_helpdesk.ai_assist import classify_with_ai

		result = classify_with_ai(doc)
	except Exception:
		frappe.logger().debug("AI classification skipped", exc_info=True)
		return False

	if not result:
		return False

	if result.get("ticket_type"):
		doc.ticket_type = result["ticket_type"]
	if result.get("agent_group"):
		doc.agent_group = result["agent_group"]
	if result.get("sub_issue_type"):
		resolved_sub = _resolve_sub_issue(result["sub_issue_type"], doc.ticket_type)
		if resolved_sub:
			doc.sub_issue_type = resolved_sub
	if result.get("priority"):
		doc.priority = result["priority"]

	doc.flags.mcx_ai_classified = True
	return bool(result.get("ticket_type") or result.get("agent_group"))
