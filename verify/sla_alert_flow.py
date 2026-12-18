import sys
from datetime import datetime
from unittest.mock import patch

import frappe
from helpdesk.consts import DEFAULT_SLA

from mcx_helpdesk.mcx_helpdesk.sla_alerts import process_proactive_sla_alerts
from mcx_helpdesk.setup.automation import ensure_sla_alert_settings
from mcx_helpdesk.setup.demo import setup_demo_site
from mcx_helpdesk.setup.install import ensure_default_sla


def run(site):
	if site != "mcx-sow-smoke.localhost":
		raise SystemExit("Run this test on the isolated MCX site.")
	frappe.init(site=site, sites_path=".")
	frappe.connect()
	frappe.set_user("Administrator")
	try:
		frappe.conf.mcx_helpdesk_demo_mode = True
		setup_demo_site()
		ensure_default_sla()
		ensure_sla_alert_settings()
		frappe.conf.mcx_helpdesk_demo_mode = False
		member = frappe.get_doc(
			{
				"doctype": "User",
				"email": "sla-alert-member@example.test",
				"first_name": "SLA Alert Member",
				"send_welcome_email": 0,
				"user_type": "Website User",
				"roles": [{"role": "HD Customer"}],
			}
		).insert()
		ticket = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": "Synthetic approaching and imminent SLA breach",
				"description": "Controlled-clock proactive alert scenario.",
				"raised_by": member.name,
				"agent_group": "Trading",
				"sla": DEFAULT_SLA,
			}
		).insert()
		start = datetime(2026, 12, 21, 10)
		deadline = datetime(2026, 12, 21, 18)
		frappe.db.set_value(
			"HD Ticket",
			ticket.name,
			{
				"agreement_status": "First Response Due",
				"service_level_agreement_creation": start,
				"response_by": deadline,
				"mcx_sla_risk_level": "None",
				"mcx_sla_risk_notified_level": "None",
			},
		)
		settings = frappe.get_single("MCX SLA Alert Settings")
		settings.enabled = 1
		settings.warning_threshold_pct = 75
		settings.critical_threshold_pct = 90
		settings.notify_assignee = 0
		settings.notify_supervisor = 0
		settings.save(ignore_permissions=True)
		row_fields = [
			"name",
			"agreement_status",
			"response_by",
			"resolution_by",
			"service_level_agreement_creation",
			"creation",
			"mcx_sla_risk_level",
			"mcx_sla_risk_target",
			"mcx_sla_risk_notified_level",
		]

		def get_test_row(*_args, **_kwargs):
			return [frappe.db.get_value("HD Ticket", ticket.name, row_fields, as_dict=True)]

		with (
			patch("mcx_helpdesk.mcx_helpdesk.sla_alerts._notify_risk") as notify,
			patch("mcx_helpdesk.mcx_helpdesk.sla_alerts._dispatch_workflow") as workflow,
			patch("mcx_helpdesk.mcx_helpdesk.sla_alerts.frappe.get_all", side_effect=get_test_row),
			patch.object(frappe.db, "commit") as commit,
		):
			process_proactive_sla_alerts(now=datetime(2026, 12, 21, 15, 59, 59))
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_risk_level") == "None"
			assert notify.call_count == 0
			process_proactive_sla_alerts(now=datetime(2026, 12, 21, 16))
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_risk_level") == "Warning"
			assert notify.call_count == 1
			process_proactive_sla_alerts(now=datetime(2026, 12, 21, 16))
			assert notify.call_count == 1, "same risk level must not send duplicate alerts"
			process_proactive_sla_alerts(now=datetime(2026, 12, 21, 17, 11, 59))
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_risk_level") == "Warning"
			process_proactive_sla_alerts(now=datetime(2026, 12, 21, 17, 12))
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_risk_level") == "Critical"
			assert notify.call_count == 2
			assert [call.args[1] for call in notify.call_args_list] == ["Warning", "Critical"]
			assert workflow.call_count == 2
			process_proactive_sla_alerts(now=deadline)
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_risk_level") == "None"
			assert frappe.db.get_value("HD Ticket", ticket.name, "mcx_sla_risk_notified_level") == "None"
			assert commit.call_count == 0, "Frappe must manage the scheduler transaction boundary"
		print("PASS: controlled-clock pre-breach thresholds, exact boundaries, deduplication, expiry reset and transaction boundary")
	finally:
		frappe.db.rollback()
		frappe.destroy()


if __name__ == "__main__":
	run(sys.argv[1])
