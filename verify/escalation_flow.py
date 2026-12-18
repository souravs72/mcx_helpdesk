import sys
from datetime import datetime
from unittest.mock import patch

from frappe.utils import get_datetime


def run(site: str):
	import frappe
	from mcx_helpdesk.mcx_helpdesk.escalation import (
		apply_escalation,
		process_sla_breach_escalations,
		reset_recovered_tickets,
	)
	from helpdesk.consts import DEFAULT_SLA
	from mcx_helpdesk.setup.demo import setup_demo_site
	from mcx_helpdesk.setup.install import ensure_default_sla
	from mcx_helpdesk.setup.escalation import ensure_escalation_setup


	site = sys.argv[1]
	if site != "mcx-sow-smoke.localhost":
		raise SystemExit("Run this test on the isolated MCX site.")
	frappe.init(site=site, sites_path=".")
	frappe.connect()
	frappe.set_user("Administrator")  # nosemgrep: tmp.frappe-semgrep-rules.rules.security.frappe-setuser -- synthetic admin test context
	try:
		frappe.conf.mcx_helpdesk_demo_mode = True
		setup_demo_site()
		ensure_default_sla()
		ensure_escalation_setup()
		frappe.conf.mcx_helpdesk_demo_mode = False
		frappe.db.set_single_value("MCX Escalation Settings", "reescalate_after_business_hours", 2)
		member = frappe.get_doc(
			doctype="User",
			email="escalation-member@example.test",
			first_name="Synthetic Escalation Member",
			send_welcome_email=0,
			user_type="Website User",
			roles=[{"role": "HD Customer"}],
		).insert()
		ticket = frappe.get_doc(
			doctype="HD Ticket",
			subject="Synthetic trading SLA breach",
			description="Controlled-calendar escalation scenario.",
			raised_by=member.name,
			agent_group="Trading",
			sla=DEFAULT_SLA,
		).insert()
		frappe.db.set_value(
			"HD Ticket",
			ticket.name,
			{
				"agreement_status": "Failed",
				"mcx_escalation_level": 0,
				"mcx_sla_breach_escalated": 0,
				"mcx_last_escalated_on": None,
			},
		)
		friday_17 = datetime(2026, 12, 18, 17)
		monday_10 = datetime(2026, 12, 21, 10)
		monday_11 = datetime(2026, 12, 21, 11)
		monday_13 = datetime(2026, 12, 21, 13)
		monday_15 = datetime(2026, 12, 21, 15)
		monday_17 = datetime(2026, 12, 21, 17)
		test_now = [friday_17]
		with patch("mcx_helpdesk.mcx_helpdesk.escalation.now_datetime", side_effect=lambda: test_now[0]), patch(
			"mcx_helpdesk.mcx_helpdesk.escalation.frappe.sendmail"
		) as sendmail, patch("mcx_helpdesk.mcx_helpdesk.escalation.frappe.enqueue") as enqueue:
			apply_escalation(ticket.name, now=test_now[0])
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 1
			process_sla_breach_escalations(now=monday_10)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 1
			process_sla_breach_escalations(now=monday_11)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 2
			process_sla_breach_escalations(now=monday_13)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 3

			settings = frappe.get_single("MCX Escalation Settings")
			l4_user = settings.l4_user
			settings.l4_user = None
			settings.save()
			try:
				apply_escalation(ticket.name, now=monday_15)
			except frappe.ValidationError:
				pass
			else:
				raise AssertionError("Missing L4 target was silently accepted")
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 3
			settings.l4_user = l4_user
			settings.save()
			process_sla_breach_escalations(now=monday_15)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 4
			process_sla_breach_escalations(now=monday_17)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 5
			process_sla_breach_escalations(now=monday_17)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 5
			tuesday_11 = datetime(2026, 12, 22, 11)
			apply_escalation(ticket.name, now=tuesday_11)
			assert get_datetime(
				frappe.db.get_value("HD Ticket", ticket.name, "mcx_last_escalated_on")
			) == tuesday_11
			assert sendmail.call_count == 2
			assert enqueue.call_count >= 5

		frappe.db.set_value("HD Ticket", ticket.name, "agreement_status", "Fulfilled")
		reset_recovered_tickets()
		assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_escalation_level") == 0
		assert not frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_breach_escalated")
		assert not frappe.db.get_value("HD Ticket", ticket.name, "mcx_last_escalated_on")
		print("PASS: SLA-aware L1-L5 escalation, weekend business-hour gating, retry idempotency and recovery reset")
	finally:
		frappe.db.rollback()
		frappe.destroy()


if __name__ == "__main__":
	run(sys.argv[1])
