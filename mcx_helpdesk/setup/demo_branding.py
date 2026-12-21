"""Explicit Bench-only refresh of unchanged showcase fixtures."""

import re
from email import policy
from email.parser import Parser

import frappe

from mcx_helpdesk.showcase_config import showcase_enabled


def assignment_message(raw: str, brand: str) -> str:
	"""Keep MIME headers, links and body intact. Skip unfamiliar encodings or layouts."""
	if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .-]{0,29}", brand):
		return raw
	mail = Parser(policy=policy.default).parsestr(raw)
	subject = str(mail.get("Subject", ""))
	if not any(
		marker in subject
		for marker in ("HD Ticket [MCX AI DEMO]", "HD Ticket [MCX SHOWCASE]", "CRM Lead MCX Showcase")
	):
		return raw
	parts = list(mail.walk())
	if any(p.get("Content-Transfer-Encoding") != "quoted-printable" for p in parts if not p.is_multipart()):
		return raw
	plain = re.compile(r"(?m)^Frappe(?= \(https?://[^\r\n]+\)\r?\n\r?\nAssignment Update)")
	span = 'valign=3D"middle">Frappe</span>'
	if len(plain.findall(raw)) != 1 or raw.count(span) != 1:
		return raw
	updated = plain.sub(brand, raw).replace(span, span.replace("Frappe", brand))
	if any(len(line) > 76 and brand in line for line in updated.splitlines()):
		return raw
	return updated


def _welcome() -> int:
	from frappe.utils.html_utils import sanitize_html
	from helpdesk.setup.welcome_ticket import AUTHOR_EMAIl, CONTENT

	raw = CONTENT.replace("{{ first_name }}", "there").removesuffix("\n")
	original = sanitize_html(raw, linkify=True)
	replacement = frappe.get_template("templates/mcx_welcome.html").render()
	count = 0
	filters = {
		"subject": "Welcome to Helpdesk",
		"owner": "Administrator",
		"raised_by": AUTHOR_EMAIl,
		"via_customer_portal": 1,
	}
	for name in frappe.get_all("HD Ticket", filters=filters, pluck="name"):
		ticket = frappe.get_doc("HD Ticket", name, for_update=True)
		if ticket.description != original or frappe.db.exists(
			"MCX Legal Hold", {"ticket": name, "active": 1}
		):
			continue
		if frappe.db.exists("MCX Ticket Archive", {"ticket": name}):
			continue
		links = frappe.get_all(
			"Communication", filters={"reference_doctype": "HD Ticket", "reference_name": name}, pluck="name"
		)
		if len(links) != 1:
			continue
		message = frappe.get_doc("Communication", links[0], for_update=True)
		if message.content != raw or message.sent_or_received != "Received" or message.reference_name != name:
			continue
		# Avoid dispatching another ticket notification or running AI on installer copy.
		message.db_set("content", replacement, update_modified=False)
		ticket.db_set("description", replacement, update_modified=False)
		count += 1
	return count


def refresh():
	frappe.only_for("System Manager")
	if not (showcase_enabled() and frappe.conf.mcx_brand_desk and frappe.conf.mute_emails):
		frappe.throw(
			frappe._("Requires a branded showcase with mail delivery muted."), frappe.PermissionError
		)
	brand = frappe.get_website_settings("app_name") or "Helpdesk"
	changed = 0
	for name in frappe.get_all(
		"Email Queue", filters={"status": "Not Sent", "message": ["like", "%Frappe</span>%"]}, pluck="name"
	):
		doc = frappe.get_doc("Email Queue", name, for_update=True)
		if (
			doc.status != "Not Sent"
			or not doc.recipients
			or any(
				r.status != "Not Sent" or not r.recipient.endswith((".example.test", "@example.test"))
				for r in doc.recipients
			)
		):
			continue
		updated = assignment_message(doc.message, brand)
		if updated != doc.message:
			frappe.db.set_value("Email Queue", name, "message", updated)
			changed += 1
	return {"assignments": changed, "welcome": _welcome()}
