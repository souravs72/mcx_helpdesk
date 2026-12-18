# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from mcx_helpdesk.mcx_helpdesk.sla_alerts import (
	SLA_RISK_CRITICAL,
	SLA_RISK_NONE,
	SLA_RISK_WARNING,
	_log_activity,
	_risk_level_for_pct,
)
from mcx_helpdesk.mcx_helpdesk.sla_settings import get_sla_alert_settings


class TestSlaAlerts(FrappeTestCase):
	def test_risk_level_thresholds(self):
		settings = {"warning_threshold_pct": 75, "critical_threshold_pct": 90}
		self.assertEqual(_risk_level_for_pct(50, settings), SLA_RISK_NONE)
		self.assertEqual(_risk_level_for_pct(75, settings), SLA_RISK_WARNING)
		self.assertEqual(_risk_level_for_pct(89, settings), SLA_RISK_WARNING)
		self.assertEqual(_risk_level_for_pct(90, settings), SLA_RISK_CRITICAL)
		self.assertEqual(_risk_level_for_pct(100, settings), SLA_RISK_CRITICAL)

	def test_settings_defaults(self):
		settings = get_sla_alert_settings()
		self.assertIn("warning_threshold_pct", settings)
		self.assertIn("critical_threshold_pct", settings)
		self.assertLess(settings["warning_threshold_pct"], settings["critical_threshold_pct"])

	def test_log_activity_writes_info_comment(self):
		ticket = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": "SLA activity log",
				"description": "SLA activity log",
			}
		)
		ticket.insert()
		_log_activity(ticket.name, "Warning", "First Response", 77.0, 7)
		content = frappe.db.get_value(
			"Comment",
			{
				"reference_doctype": "HD Ticket",
				"reference_name": ticket.name,
				"comment_type": "Info",
			},
			"content",
		)
		self.assertIn("Proactive SLA alert", content or "")
		self.assertIn("77", content or "")
