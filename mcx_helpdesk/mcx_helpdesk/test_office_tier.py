# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from mcx_helpdesk.constants import OFFICE_TIERS

PORTAL_EMAIL = "office.tier.portal@example.com"


class TestOfficeTier(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		from mcx_helpdesk.setup.install import ensure_custom_fields, ensure_ticket_template_field
		from mcx_helpdesk.setup.sync import sync_mcx_helpdesk

		sync_mcx_helpdesk()
		ensure_custom_fields()
		ensure_ticket_template_field()
		if not frappe.db.has_column("HD Ticket", "mcx_office_tier"):
			raise cls.failureException("HD Ticket.mcx_office_tier was not created")
		frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 0)

	def setUp(self):
		self._search_patch = patch("frappe.utils.global_search.sync_value_in_queue")
		self._search_patch.start()
		frappe.set_user("Administrator")

	def tearDown(self):
		self._search_patch.stop()
		frappe.set_user("Administrator")

	def test_custom_field_metadata(self):
		row = frappe.get_doc("Custom Field", "HD Ticket-mcx_office_tier")
		self.assertEqual(row.fieldtype, "Select")
		self.assertTrue((row.options or "").startswith("\n"))
		self.assertEqual(
			tuple(line for line in (row.options or "").splitlines() if line),
			OFFICE_TIERS,
		)
		self.assertEqual(int(row.permlevel or 0), 8)
		self.assertEqual(int(row.in_standard_filter or 0), 0)
		self.assertEqual(row.insert_after, "agent_group")

	def test_empty_office_tier_is_allowed(self):
		ticket = self._make_ticket()
		self.assertFalse(ticket.get("mcx_office_tier"))

	def test_valid_office_tiers_save(self):
		for tier in OFFICE_TIERS:
			ticket = self._make_ticket(subject=f"Office {tier}")
			ticket.reload()
			ticket.mcx_office_tier = tier
			ticket.save()
			ticket.reload()
			self.assertEqual(ticket.mcx_office_tier, tier)

	def test_invalid_office_tier_is_rejected(self):
		ticket = self._make_ticket()
		ticket.reload()
		ticket.mcx_office_tier = "Trading"
		with self.assertRaises(frappe.ValidationError):
			ticket.save()

	def test_portal_insert_cannot_persist_office_tier(self):
		self._ensure_portal_user()
		frappe.set_user(PORTAL_EMAIL)
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": "Portal office",
				"description": "Portal office",
				"raised_by": PORTAL_EMAIL,
				"mcx_office_tier": "Front Office",
			}
		)
		previous = getattr(frappe.flags, "initial_sync", False)
		frappe.flags.initial_sync = True
		try:
			doc.insert()
		finally:
			frappe.flags.initial_sync = previous
		stored = frappe.db.get_value("HD Ticket", doc.name, "mcx_office_tier")
		self.assertFalse(stored)

	def test_get_one_strips_office_tier_for_portal(self):
		from mcx_helpdesk.api.ticket import get_one

		self._ensure_portal_user()
		ticket = self._make_ticket(raised_by=PORTAL_EMAIL)
		ticket.reload()
		ticket.mcx_office_tier = "Front Office"
		ticket.save()
		frappe.set_user("Administrator")
		agent_view = get_one(ticket.name, is_customer_portal=False)
		self.assertEqual(agent_view.get("mcx_office_tier"), "Front Office")
		frappe.set_user(PORTAL_EMAIL)
		portal_view = get_one(ticket.name, is_customer_portal=True)
		self.assertFalse(portal_view.get("mcx_office_tier"))

	def test_child_does_not_inherit_office_tier(self):
		from mcx_helpdesk.mcx_helpdesk.child_tickets import create_child_ticket

		if not frappe.db.has_column("HD Ticket", "parent_ticket"):
			self.skipTest("parent_ticket is not installed")
		parent = self._make_ticket()
		parent.reload()
		parent.agent_group = "IT"
		parent.mcx_office_tier = "Front Office"
		parent.save()
		child = create_child_ticket(parent.name, "Internal office follow-up")
		child_doc = frappe.get_doc("HD Ticket", child["name"])
		self.assertFalse(child_doc.get("mcx_office_tier"))
		self.assertEqual(child_doc.agent_group, "IT")

	def test_supervisor_queue_filters_office_tier(self):
		from mcx_helpdesk.api.supervisor import get_supervisor_queue
		from mcx_helpdesk.mcx_helpdesk.sla_settings import _defaults

		front = self._make_queue_ticket("Front Office")
		middle = self._make_queue_ticket("Middle Office")
		empty = self._make_queue_ticket("")
		self._ensure_manager_role()
		with patch(
			"mcx_helpdesk.api.supervisor.get_sla_alert_settings",
			return_value=_defaults(),
		):
			all_rows = get_supervisor_queue(limit=200)
			names = {row["name"] for row in all_rows["tickets"]}
			self.assertIn(front.name, names)
			self.assertIn(middle.name, names)
			self.assertIn(empty.name, names)
			self.assertEqual(
				next(row["office_tier"] for row in all_rows["tickets"] if row["name"] == front.name),
				"Front Office",
			)
			front_only = get_supervisor_queue(office_tier="Front Office", limit=200)
			front_names = {row["name"] for row in front_only["tickets"]}
			self.assertIn(front.name, front_names)
			self.assertNotIn(middle.name, front_names)
			self.assertNotIn(empty.name, front_names)

	def test_template_office_tier_is_agents_only(self):
		template = frappe.get_doc("HD Ticket Template", "Default")
		row = next((f for f in template.fields if f.fieldname == "mcx_office_tier"), None)
		self.assertIsNotNone(row)
		self.assertEqual(row.visible_to, "Agents")

	def _make_ticket(self, subject="Office ticket", **kwargs):
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": subject,
				"description": kwargs.pop("description", "Office description"),
				"raised_by": kwargs.pop("raised_by", "office.sender@example.com"),
				**kwargs,
			}
		)
		previous = getattr(frappe.flags, "initial_sync", False)
		frappe.flags.initial_sync = True
		try:
			doc.insert(ignore_permissions=True)
		finally:
			frappe.flags.initial_sync = previous
		doc.reload()
		return doc

	def _make_queue_ticket(self, office_tier: str):
		ticket = self._make_ticket(subject=f"Queue {office_tier or 'empty'}")
		now = now_datetime()
		values = {
			"status": "Open",
			"status_category": "Open",
			"agreement_status": "First Response Due",
			"response_by": add_to_date(now, hours=2),
			"service_level_agreement_creation": now,
			"creation": now,
		}
		if office_tier:
			values["mcx_office_tier"] = office_tier
		frappe.db.set_value("HD Ticket", ticket.name, values, update_modified=False)
		ticket.reload()
		return ticket

	def _ensure_manager_role(self):
		user = frappe.get_doc("User", "Administrator")
		roles = {row.role for row in user.roles}
		if "Agent Manager" not in roles:
			user.add_roles("Agent Manager")

	def _ensure_portal_user(self):
		if frappe.db.exists("User", PORTAL_EMAIL):
			return
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": PORTAL_EMAIL,
				"first_name": "Portal",
				"last_name": "Office",
				"send_welcome_email": 0,
				"user_type": "Website User",
			}
		)
		user.append("roles", {"role": "HD Customer"})
		user.insert(ignore_permissions=True)
