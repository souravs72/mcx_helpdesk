# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Auto-provision portal customers from first-time email ticket senders."""

from __future__ import annotations

import re
from email.utils import parseaddr

import frappe
from frappe.utils import cint, get_url

from mcx_helpdesk.mcx_helpdesk.ticket_classifier import SYSTEM_SENDER_RE

FREE_EMAIL_DOMAINS = frozenset(
	{
		"gmail.com",
		"googlemail.com",
		"yahoo.com",
		"hotmail.com",
		"outlook.com",
		"live.com",
		"icloud.com",
		"proton.me",
		"protonmail.com",
		"aol.com",
		"mail.com",
		"gmx.com",
		"rediffmail.com",
	}
)


def provision_from_email_ticket(doc, method=None):
	"""Create Contact / HD Customer / portal User for inbound email tickets."""
	if doc.doctype != "HD Ticket" or doc.via_customer_portal:
		return
	if doc.get("parent_ticket"):
		return
	if not _is_enabled():
		return

	email = _normalized_email(doc.get("raised_by"))
	if not email or _is_system_sender(email):
		return

	try:
		_provision_ticket_sender(doc, email)
	except Exception:
		frappe.log_error(title="MCX Customer Onboarding Failed", message=frappe.get_traceback())


def get_website_user_home_page(user: str) -> str | None:
	"""Send non-agent website users to the customer portal after login."""
	if user in ("Guest", "Administrator"):
		return None
	try:
		from helpdesk.utils import get_agent_name
	except ImportError:
		return "/helpdesk/my-tickets"

	roles = set(frappe.get_roles(user))
	if roles & {"Agent", "Agent Manager", "System Manager"} or get_agent_name(user):
		return None
	return "/helpdesk/my-tickets"


def _provision_ticket_sender(doc, email: str):
	customer = doc.customer or _resolve_customer_by_domain(email)
	if not customer and _should_auto_create_customer(email):
		customer = _ensure_hd_customer(email)

	contact = _ensure_contact(email, customer)
	updates = {}
	if contact and not doc.contact:
		updates["contact"] = contact
	if customer and not doc.customer:
		updates["customer"] = customer
	if updates:
		frappe.db.set_value("HD Ticket", doc.name, updates, update_modified=False)
		doc.update(updates)

	if not _should_send_invite():
		return

	user_created = _ensure_website_user(email)
	if user_created:
		_send_portal_invite(doc, email)


def _is_enabled() -> bool:
	return cint(frappe.conf.get("mcx_auto_provision_customers", 1)) == 1


def _should_send_invite() -> bool:
	return cint(frappe.conf.get("mcx_send_portal_invite", 1)) == 1


def _should_auto_create_customer(email: str) -> bool:
	if cint(frappe.conf.get("mcx_auto_create_customer_by_domain", 1)) != 1:
		return False
	domain = _email_domain(email)
	return bool(domain and domain not in FREE_EMAIL_DOMAINS)


def _normalized_email(value: str | None) -> str | None:
	if not value:
		return None
	email = (parseaddr(value)[1] or value).strip().lower()
	return email if "@" in email else None


def _is_system_sender(email: str) -> bool:
	domain = _email_domain(email) or ""
	return bool(SYSTEM_SENDER_RE.search(email) or SYSTEM_SENDER_RE.search(domain))


def _email_domain(email: str) -> str | None:
	if "@" not in email:
		return None
	return email.split("@", 1)[1].lower()


def _resolve_customer_by_domain(email: str) -> str | None:
	domain = _email_domain(email)
	if not domain:
		return None
	customer = frappe.db.get_value("HD Customer", {"domain": domain}, "name")
	return customer or None


def _customer_name_from_domain(domain: str) -> str:
	label = domain.split(".", 1)[0]
	label = re.sub(r"[-_]+", " ", label).strip()
	return label.title() or domain


def _ensure_hd_customer(email: str) -> str | None:
	domain = _email_domain(email)
	if not domain:
		return None

	existing = frappe.db.get_value("HD Customer", {"domain": domain}, "name")
	if existing:
		return existing

	customer_name = _customer_name_from_domain(domain)
	if frappe.db.exists("HD Customer", customer_name):
		frappe.db.set_value("HD Customer", customer_name, "domain", domain, update_modified=False)
		return customer_name

	doc = frappe.get_doc(
		{
			"doctype": "HD Customer",
			"customer_name": customer_name,
			"domain": domain,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _ensure_contact(email: str, customer: str | None) -> str | None:
	existing = frappe.db.get_value("Contact", {"email_id": email}, "name")
	if existing:
		if customer:
			_link_contact_to_customer(existing, customer)
		return existing

	local_part = email.split("@", 1)[0]
	doc = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": local_part.replace(".", " ").replace("_", " ").title() or "Customer",
			"email_id": email,
		}
	)
	if customer:
		doc.append("links", {"link_doctype": "HD Customer", "link_name": customer})
	doc.insert(ignore_permissions=True)
	return doc.name


def _link_contact_to_customer(contact_name: str, customer_name: str):
	if not frappe.db.exists("HD Customer", customer_name):
		return
	contact = frappe.get_doc("Contact", contact_name)
	if any(link.link_name == customer_name for link in contact.links):
		return
	contact.append("links", {"link_doctype": "HD Customer", "link_name": customer_name})
	contact.save(ignore_permissions=True)


def _ensure_website_user(email: str) -> bool:
	if frappe.db.exists("User", email):
		return False

	local_part = email.split("@", 1)[0]
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": local_part.replace(".", " ").replace("_", " ").title() or "Customer",
			"user_type": "Website User",
			"send_welcome_email": 0,
		}
	)
	user.insert(ignore_permissions=True)
	return True


def _send_portal_invite(doc, email: str):
	user = frappe.get_doc("User", email)
	ticket_path = f"/helpdesk/my-tickets/{doc.name}"
	frappe.cache.hset("redirect_after_login", user.name, ticket_path)

	reset_link = user._reset_password()
	invite_link = get_url(f"{reset_link}&redirect_to={ticket_path}")
	portal_link = get_url(ticket_path)
	site_name = frappe.db.get_default("site_name") or frappe.local.site

	message = f"""
<p>Dear Customer,</p>
<p>We received your support request and created ticket
<strong>#{frappe.utils.escape_html(doc.name)}</strong>.</p>
<p><strong>Subject:</strong> {frappe.utils.escape_html(doc.subject or "")}</p>
<p>Set your portal password to track and reply to this ticket:</p>
<p><a href="{invite_link}">Activate your portal account</a></p>
<p>After activation you will be taken directly to your ticket. You can also open it here:</p>
<p><a href="{portal_link}">View ticket #{frappe.utils.escape_html(doc.name)}</a></p>
<p>Regards,<br>{frappe.utils.escape_html(site_name)} Support</p>
"""
	frappe.sendmail(
		recipients=[email],
		subject=f"Ticket #{doc.name}: activate your support portal account",
		message=message,
		reference_doctype="HD Ticket",
		reference_name=doc.name,
		email_headers={"X-Auto-Generated": "mcx-portal-invite"},
	)
