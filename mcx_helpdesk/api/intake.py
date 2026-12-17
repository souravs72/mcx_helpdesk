# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import hashlib
import json
from html import escape

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import validate_email_address
from frappe.utils.messages import clear_last_message
from helpdesk.utils import get_customers, is_agent_manager

RECEIPT_DOCTYPE = "MCX Intake Event"
CHANNELS = frozenset({"API", "Phone"})


def digest(values: tuple[str, ...]) -> str:
	encoded = json.dumps(values, ensure_ascii=True, separators=(",", ":"))
	return hashlib.sha256(encoded.encode()).hexdigest()


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=120, seconds=60, user_based=True)
def create_ticket(channel: str, event_id: str, contact: str, subject: str, message: str) -> dict:
	"""Create a ticket for a known contact and acknowledge its stable source event."""
	frappe.only_for("Agent Manager")
	if not is_agent_manager():
		frappe.throw(_("An active Helpdesk agent manager is required."), frappe.PermissionError)
	frappe.has_permission("HD Ticket", "create", throw=True)

	event_id, contact, subject, message = (value.strip() for value in (event_id, contact, subject, message))
	if channel not in CHANNELS:
		frappe.throw(_("Channel must be API or Phone."))
	if not event_id or len(event_id) > 140 or not contact or len(contact) > 140:
		frappe.throw(_("Provide a valid event ID and Contact."))
	if not subject or len(subject) > 140 or not message or len(message) > 20000:
		frappe.throw(_("Provide a subject of up to 140 characters and a message of up to 20,000 characters."))

	key = digest((frappe.session.user, channel, event_id))
	payload_digest = digest((contact, subject, message))
	receipt = frappe.get_doc(
		{
			"doctype": RECEIPT_DOCTYPE,
			"event_key": key,
			"channel": channel,
			"payload_digest": payload_digest,
		}
	)
	# Isolate the expected collision so PostgreSQL can continue the request transaction.
	frappe.db.savepoint("mcx_intake_receipt")
	try:
		receipt.insert(ignore_permissions=True)
	except frappe.DuplicateEntryError:
		frappe.db.rollback(save_point="mcx_intake_receipt")
		clear_last_message()
		existing = frappe.db.get_value(
			RECEIPT_DOCTYPE, key, ["payload_digest", "ticket"], as_dict=True, for_update=True
		)
		if not existing or not existing.ticket or existing.payload_digest != payload_digest:
			frappe.throw(_("This source event cannot be replayed with different ticket details."))
		# The winner can commit after this request opened its read snapshot.
		ticket = frappe.get_doc("HD Ticket", existing.ticket, for_update=True)
		ticket.check_permission("read")
		return {"ticket": existing.ticket, "created": False}

	frappe.has_permission("Contact", "read", contact, throw=True)
	address = frappe.db.get_value("Contact", contact, "email_id")
	email = validate_email_address(address) if address else None
	if not email or email != address or "," in email:
		frappe.throw(_("The Contact must have a valid email address."))

	customers = get_customers(contact=contact)
	ticket = frappe.get_doc(
		{
			"doctype": "HD Ticket",
			"raised_by": email,
			"contact": contact,
			"customer": customers[0] if len(customers) == 1 else None,
			"subject": subject,
			"description": "<br>".join(escape(line) for line in message.splitlines()),
		}
	)
	ticket.insert()
	receipt.db_set("ticket", ticket.name)
	return {"ticket": ticket.name, "created": True}
