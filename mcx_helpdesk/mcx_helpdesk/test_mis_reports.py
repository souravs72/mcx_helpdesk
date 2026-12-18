# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from mcx_helpdesk.api.reports import get_mis_catalogue
from mcx_helpdesk.mcx_helpdesk.report.utils import (
	parse_filters,
	run_ageing_and_backlog,
	run_escalation_and_breach,
	run_revoked_and_child,
	run_sla_compliance,
	run_team_workload,
	run_ticket_volume,
	run_top_issues,
)


class TestMisReports(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_catalogue_lists_fourteen_and_fourteen_ready(self):
		rows = get_mis_catalogue()
		mis = [r for r in rows if r.get("section") != "helpdesk"]
		helpdesk = [r for r in rows if r.get("section") == "helpdesk"]
		self.assertEqual(len(mis), 14)
		self.assertEqual(sum(1 for r in mis if r["available"]), 14)
		self.assertEqual(len(helpdesk), 5)
		self.assertTrue(all(r["available"] and r["url"] for r in helpdesk))
		self.assertIn("Ticket%20Volume%20and%20Trend", mis[0]["url"])
		self.assertIn("Ticket%20Analytics", helpdesk[0]["url"])

	def test_filters_reject_non_string_department(self):
		with self.assertRaises(frappe.ValidationError):
			parse_filters({"department": {"value": "IT"}})

	def test_volume_and_sla_execute(self):
		filters = {"from_date": add_days(nowdate(), -30), "to_date": nowdate(), "group_by": "Department"}
		columns, data, *_ = run_ticket_volume(filters)
		self.assertTrue(columns)
		self.assertIsInstance(data, list)
		columns, data, *_ = run_sla_compliance(filters)
		self.assertTrue(columns)
		columns, data, *_ = run_escalation_and_breach(filters)
		self.assertTrue(columns)
		columns, data, *_ = run_ageing_and_backlog(filters)
		self.assertTrue(columns)
		columns, data, *_ = run_team_workload(filters)
		self.assertTrue(columns)
		columns, data, *_ = run_top_issues(filters)
		self.assertTrue(columns)
		columns, data, *_ = run_revoked_and_child({**filters, "tracker": "Both"})
		self.assertTrue(columns)
		self.assertIsInstance(data, list)

	def test_volume_daily_weekly_monthly_do_not_raise(self):
		base = {"from_date": add_days(nowdate(), -30), "to_date": nowdate()}
		for group_by in ("Daily", "Weekly", "Monthly"):
			columns, data, _message, chart = run_ticket_volume({**base, "group_by": group_by})
			self.assertTrue(columns)
			self.assertIsInstance(data, list)
			self.assertEqual(chart["type"], "line" if len(data) > 1 else "bar")

	def test_member_360_requires_customer(self):
		from mcx_helpdesk.mcx_helpdesk.report.utils import run_member_360

		with self.assertRaises(frappe.ValidationError):
			run_member_360({"from_date": add_days(nowdate(), -30), "to_date": nowdate()})
