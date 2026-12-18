import sys
from email.message import EmailMessage
from contextlib import contextmanager

import frappe
from frappe.email.receive import InboundMail

from mcx_helpdesk.api.ticket_status import apply_status
from mcx_helpdesk.mcx_helpdesk.workflow_engine import _execute_action

site = sys.argv[1]
if site != "mcx-sow-smoke.localhost":
	raise SystemExit("Run this test on the isolated MCX site.")
frappe.init(site=site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")


@contextmanager
def expect_error(error_type):
	try:
		yield
	except error_type:
		pass
	else:
		raise AssertionError(f"Expected {error_type.__name__}")


def make_user(email, role):
	return frappe.get_doc(
		doctype="User", email=email, first_name=role, send_welcome_email=0, roles=[{"role": role}]
	).insert()


def closed_ticket(subject, status="Closed"):
	ticket = frappe.get_doc(
		doctype="HD Ticket", subject=subject, raised_by="demo-member@example.test", description="Synthetic initial report."
	).insert()
	ticket.reload()
	ticket.status = status
	ticket.mcx_status_reason = "Fixture setup for reopen flow."
	ticket.flags.mcx_status_reason = ticket.mcx_status_reason
	ticket.flags.mcx_approved_status_change = True
	return ticket.save()


try:
	agent = make_user("reopen-agent@example.test", "Agent")
	manager = make_user("reopen-manager@example.test", "Agent Manager")
	member = frappe.get_doc(
		doctype="User",
		email="demo-member@example.test",
		first_name="Demo Member",
		send_welcome_email=0,
		user_type="Website User",
		roles=[{"role": "HD Customer"}],
	).insert()
	main = closed_ticket("Synthetic closed ticket")
	automatic = closed_ticket("Inbound reply should reopen this synthetic ticket")
	portal = closed_ticket("Portal reply should reopen this resolved synthetic ticket", status="Resolved")
	name = main.name
	reopen_status = main.ticket_reopen_status
	assert reopen_status

	frappe.set_user(agent.name)
	with expect_error(frappe.ValidationError):
		apply_status(name, "Revoked", " ")
	for target in (reopen_status, "Replied"):
		with expect_error(frappe.ValidationError):
			direct = frappe.get_doc("HD Ticket", name)
			direct.status = target
			direct.save()

	with expect_error(frappe.ValidationError):
		_execute_action(
			frappe.get_doc("HD Ticket", name),
			frappe._dict(action_type="Set Field", field_name="status", value="Replied"),
			{},
		)
	frappe.conf.mcx_helpdesk_reopen_requires_supervisor = True
	with expect_error(frappe.PermissionError):
		apply_status(name, "Revoked", "An unresolved trading symptom was reported.")
	assert frappe.db.get_value("HD Ticket", name, "status") == "Closed"

	frappe.set_user(manager.name)
	assert apply_status(name, reopen_status, "An unresolved trading symptom was reported.") == {
		"name": name,
		"status": reopen_status,
	}
	with expect_error(frappe.ValidationError):
		apply_status(name, "Revoked", "Repeated request.")
	assert (
		frappe.db.count(
			"Comment",
			{
				"reference_doctype": "HD Ticket",
				"reference_name": name,
				"comment_type": "Info",
				"content": ["like", "Reopened:%"],
			},
		)
		== 1
	)
	frappe.set_user(member.name)
	assert frappe.has_permission("HD Ticket", "read", portal.name)
	frappe.get_doc("HD Ticket", portal.name).create_communication_via_contact("A new portal reply came in.")
	assert frappe.db.get_value("HD Ticket", portal.name, "status") == reopen_status

	frappe.set_user("Administrator")
	parent_communication = frappe.db.get_value(
		"Communication", {"reference_doctype": "HD Ticket", "reference_name": automatic.name}, "name"
	)
	frappe.db.set_value("Communication", parent_communication, "message_id", "mcx-reopen-parent@example.test")
	mailbox = frappe.get_doc("Email Account", "MCX independent mailbox")
	mailbox.append_to = "HD Ticket"
	mail = EmailMessage()
	mail["From"] = member.name
	mail["To"] = mailbox.email_id
	mail["Subject"] = f"Re: {automatic.subject}"
	mail["Message-ID"] = "<mcx-reopen-reply@example.test>"
	mail["In-Reply-To"] = "<mcx-reopen-parent@example.test>"
	mail.set_content("This inbound email reopens the existing request.")
	frappe.set_user(manager.name)
	communication = InboundMail(mail.as_bytes(), mailbox).process()
	assert communication.reference_name == automatic.name
	assert frappe.db.get_value("HD Ticket", automatic.name, "status") == reopen_status
	print("PASS: reason checks, supervisor authorization, one private note and native automatic reopen")
finally:
	frappe.db.rollback()
	frappe.destroy()
