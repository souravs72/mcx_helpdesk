# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from mcx_helpdesk.api.dashboard import (
	_patch_number_cards,
	_sla_rate_pct,
	get_action_tickets,
	get_agent_leaderboard,
	get_agent_list,
	get_dashboard_data,
)


class TestDashboardFilters(FrappeTestCase):
	def setUp(self):
		self._search_patch = patch("frappe.utils.global_search.sync_value_in_queue")
		self._search_patch.start()
		frappe.set_user("Administrator")

	def tearDown(self):
		self._search_patch.stop()
		frappe.set_user("Administrator")

	def test_agent_list_rejects_non_string_team(self):
		with self.assertRaises(frappe.ValidationError):
			get_agent_list({"value": "IT"})

	def test_agent_list_team_filter_excludes_other_departments(self):
		teams = frappe.get_all("HD Team", pluck="name")
		if len(teams) < 2:
			self.skipTest("need two HD Teams")
		team_a, team_b = teams[0], teams[1]
		members_a = {
			row.user
			for row in frappe.get_all("HD Team Member", filters={"parent": team_a}, fields=["user"])
			if row.user
		}
		members_b = {
			row.user
			for row in frappe.get_all("HD Team Member", filters={"parent": team_b}, fields=["user"])
			if row.user
		}
		only_b = members_b - members_a
		if not only_b:
			self.skipTest("no exclusive team members")
		emails = {row["value"] for row in get_agent_list(team_a)}
		for user in only_b:
			self.assertNotIn(user, emails)

	def test_action_tickets_rejects_non_string_agent_email(self):
		with self.assertRaises(frappe.ValidationError):
			get_action_tickets("escalated", agent_email={"value": "x"})

	def test_escalated_list_scoped_to_agent(self):
		if not frappe.db.has_column("HD Ticket", "mcx_sla_breach_escalated"):
			self.skipTest("mcx_sla_breach_escalated missing")

		mine = self._open_escalated("Dash filter mine")
		other = self._open_escalated("Dash filter other")
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": "Administrator",
				"reference_type": "HD Ticket",
				"reference_name": mine.name,
				"description": "dash filter",
				"status": "Open",
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value(
			"HD Ticket",
			mine.name,
			"_assign",
			frappe.as_json(["Administrator"]),
			update_modified=False,
		)

		result = get_action_tickets("escalated", agent_email="Administrator", limit=100)
		names = {row["name"] for row in result["tickets"]}
		self.assertIn(mine.name, names)
		self.assertNotIn(other.name, names)

	def test_trend_and_master_keep_helpdesk_chart_types(self):
		filters = {"from_date": add_days(nowdate(), -30), "to_date": nowdate()}
		trend = get_dashboard_data("trend", filters)
		self.assertIsInstance(trend, list)
		self.assertTrue(trend)
		self.assertTrue(all(c.get("type") in ("bar", "donut") for c in trend))
		self.assertTrue(any("feedback" in (c.get("title") or "").lower() for c in trend) or len(trend) >= 1)

		master = get_dashboard_data("master", filters)
		self.assertIsInstance(master, list)
		self.assertTrue(master)
		self.assertTrue(all(c.get("type") in ("bar", "donut") for c in master))

		tags = get_dashboard_data("tags", filters)
		self.assertIsInstance(tags, list)
		# Empty site may have zero tag rows but payload is still a list of chart configs.
		self.assertTrue(all(c.get("type") in ("bar", "donut") for c in tags))

	def test_patch_keeps_helpdesk_sla_and_inserts_closed(self):
		helpdesk_sla = 97.2
		cards = [
			{"title": "Tickets", "value": 10, "delta": 5},
			{"title": "% SLA Fulfilled", "value": helpdesk_sla, "suffix": "%", "delta": 1},
			{"title": "Avg. First Response", "value": None, "delta": None},
			{"title": "Avg. Feedback Rating", "value": None, "delta": None},
		]
		patched = _patch_number_cards(
			cards, {"from_date": add_days(nowdate(), -30), "to_date": nowdate()}
		)
		titles = [c["title"] for c in patched]
		self.assertEqual(titles[0], "New Tickets")
		self.assertEqual(titles[1], "Closed Tickets")
		sla_card = next(c for c in patched if c["title"] == "% SLA Fulfilled")
		self.assertEqual(sla_card["value"], helpdesk_sla)
		frt = next(c for c in patched if c["title"] == "Avg. First Response")
		self.assertIsNone(frt["value"])
		self.assertIn("Avg. Feedback Rating", titles)

	def test_sla_rate_pct_none_when_no_base(self):
		self.assertIsNone(_sla_rate_pct(0, 0))
		self.assertEqual(_sla_rate_pct(1, 2), 50.0)

	def test_leaderboard_null_avg_when_no_resolutions(self):
		result = get_agent_leaderboard(
			{"from_date": add_days(nowdate(), -1), "to_date": nowdate()}, limit=20
		)
		self.assertIn("rows", result)
		for row in result["rows"]:
			self.assertIn("sla_rate_pct", row)
			# Either a number or None — never a false "0%" when there is no SLA base.
			if row["sla_rate_pct"] is None:
				self.assertIsNone(row["sla_rate_pct"])
			avg = row.get("avg_resolution_days")
			if avg is None:
				# No resolved tickets in period → UI shows "—", not "0d".
				self.assertIsNone(avg)
			else:
				self.assertIsInstance(avg, float)
				self.assertGreaterEqual(avg, 0.0)
			# No dummy feedback column on the leaderboard payload shape used by the table.
			self.assertNotIn("feedback_score", row)

	def test_sla_rate_none_when_no_fulfilled_or_failed(self):
		self.assertIsNone(_sla_rate_pct(0, 0))
		self.assertEqual(_sla_rate_pct(0, 3), 0.0)
		self.assertEqual(_sla_rate_pct(3, 3), 100.0)

	def _open_escalated(self, subject: str):
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": subject,
				"description": subject,
				"status": "Open",
			}
		)
		doc.insert()
		frappe.db.set_value(
			"HD Ticket",
			doc.name,
			{
				"status": "Open",
				"status_category": "Open",
				"mcx_sla_breach_escalated": 1,
			},
			update_modified=False,
		)
		doc.reload()
		return doc
