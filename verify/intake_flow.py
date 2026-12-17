import sys
from email.message import EmailMessage
from unittest.mock import patch

import frappe
from frappe.email.receive import InboundMail
from helpdesk.consts import DEFAULT_SLA
from helpdesk.helpdesk.doctype.hd_ticket.api import new as create_portal_ticket

from mcx_helpdesk.api.intake import create_ticket
from mcx_helpdesk.setup.classification import ensure_classification_setup
from mcx_helpdesk.setup.demo import setup_demo_site

site = sys.argv[1]
if site != "mcx-sow-smoke.localhost":
	raise SystemExit("Run this test on the isolated MCX site.")
frappe.init(site=site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")

try:
	frappe.conf.mcx_helpdesk_demo_mode = True
	setup_demo_site()
	ensure_classification_setup()
	assert frappe.db.exists("User", "mcx.trading.agent@example.test")
	frappe.conf.mcx_helpdesk_demo_mode = False
	trading_sla = frappe.copy_doc(frappe.get_doc("HD Service Level Agreement", DEFAULT_SLA))
	trading_sla.service_level = "MCX Smoke Trading SLA"
	trading_sla.default_sla = 0
	trading_sla.condition = 'doc.agent_group == "Trading"'
	trading_sla.insert()

	manager = frappe.get_doc(
		doctype="User",
		email="intake-operator@example.test",
		first_name="Intake Operator",
		send_welcome_email=0,
		roles=[{"role": "Agent Manager"}],
	).insert()
	member = frappe.get_doc(
		doctype="User",
		email="intake-member@example.test",
		first_name="Intake Member",
		send_welcome_email=0,
		user_type="Website User",
		roles=[{"role": "HD Customer"}],
	).insert()
	unrelated = frappe.get_doc(
		doctype="User",
		email="unrelated-member@example.test",
		first_name="Unrelated Member",
		send_welcome_email=0,
		user_type="Website User",
		roles=[{"role": "HD Customer"}],
	).insert()
	frappe.get_doc(
		doctype="MCX Service Workflow",
		workflow_name="Synthetic intake transaction test",
		trigger_event="Ticket Created",
		enabled=1,
		priority=1,
		actions=[{"action_type": "Add Internal Comment", "message_template": "Receipt test workflow ran"}],
	).insert()
	frappe.get_doc(
		doctype="MCX Service Workflow",
		workflow_name="Synthetic failed workflow",
		trigger_event="Ticket Created",
		enabled=1,
		priority=2,
		actions=[
			{"action_type": "Set Field", "field_name": "priority", "value": "Urgent"},
			{"action_type": "Add Internal Comment", "message_template": "{{ doc.unavailable_field }}"},
		],
	).insert()
	frappe.set_user(manager.name)
	contact = frappe.get_doc(
		doctype="Contact",
		first_name="Intake Member",
		user=member.name,
		email_ids=[{"email_id": member.name, "is_primary": 1}],
	).insert()
	id_args = {
		"event_id": "synthetic-intake-01",
		"contact": contact.name,
		"subject": "MCX commodity order rejected",
		"message": "A synthetic member report.",
	}
	with patch("helpdesk.helpdesk.doctype.hd_ticket.hd_ticket.HDTicket.send_acknowledgement_email") as ack:
		frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 1)
		api = create_ticket(channel="API", **id_args)
		assert api["created"], api
		saved = frappe.get_doc("HD Ticket", api["ticket"])
		assert (
			saved.agent_group == "Trading" and saved.sla == trading_sla.name and saved.priority == "Medium"
		), (
			saved.agent_group,
			saved.sla,
		)
		replay = create_ticket(channel="API", **id_args)
		assert replay == {"ticket": api["ticket"], "created": False}, replay
		phone = create_ticket(channel="Phone", **id_args)
		assert phone["created"] and phone["ticket"] != api["ticket"], phone
		assert ack.call_count == 2, ack.call_count
		frappe.set_user("Administrator")
		mailbox = frappe.get_doc("Email Account", "MCX independent mailbox")
		mailbox.append_to = "HD Ticket"
		mail = EmailMessage()
		mail["From"] = member.name
		mail["To"] = mailbox.email_id
		mail["Message-ID"] = "<mcx-smoke-intake@example.test>"
		mail["Subject"] = "Order rejection via synthetic mailbox"
		mail.set_content("Email body for a synthetic order rejection.")
		email = InboundMail(mail.as_bytes(), mailbox).process()
		email_replay = InboundMail(mail.as_bytes(), mailbox).process()
		assert email.reference_doctype == "HD Ticket" and email.reference_name
		assert email_replay.reference_name == email.reference_name
		assert ack.call_count == 3, ack.call_count
		frappe.set_user(manager.name)
		assert frappe.db.exists(
			"HD Ticket Comment",
			{
				"reference_ticket": api["ticket"],
				"content": "Receipt test workflow ran",
			},
		)
		try:
			create_ticket(channel="API", **(id_args | {"message": "A different report."}))
		except frappe.ValidationError:
			pass
		else:
			raise AssertionError("Changed payload was accepted under an existing event ID")
	frappe.set_user(member.name)
	assert frappe.has_permission("HD Ticket", "read", api["ticket"])
	with patch("mcx_helpdesk.mcx_helpdesk.ticket_classifier._send_portal_acknowledgement") as portal_ack:
		portal = create_portal_ticket(
			{"subject": "Order rejection via portal", "description": "Synthetic request."}
		)
		assert portal["name"] and portal["raised_by"] == member.name
		portal_ack.assert_called_once()
	try:
		create_ticket(channel="API", **id_args)
	except frappe.PermissionError:
		pass
	else:
		raise AssertionError("A member was able to submit an integration event")
	frappe.set_user(unrelated.name)
	assert not frappe.has_permission("HD Ticket", "read", api["ticket"])
	print(
		"PASS: API, phone, Frappe email replay and native portal intake, routing SLA, workflow and member isolation"
	)
finally:
	frappe.db.rollback()
	frappe.destroy()
