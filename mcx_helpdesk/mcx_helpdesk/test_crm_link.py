# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from mcx_helpdesk.mcx_helpdesk.crm_link import (
	crm_installed,
	list_organization_tickets,
)

ORG = "MCX CRM Link Org"
CUSTOMER = "MCX CRM Link Member"
OTHER_CUSTOMER = "MCX CRM Link Other"
SALES_EMAIL = "crm.link.sales@example.com"
PORTAL_EMAIL = "crm.link.portal@example.com"
AGENT_EMAIL = "crm.link.agent@example.com"


class TestCrmOrganizationTickets(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		from mcx_helpdesk.setup.install import ensure_custom_fields
		from mcx_helpdesk.setup.sync import sync_mcx_helpdesk

		if not crm_installed():
			raise cls.failureException("CRM is not installed on this site")
		sync_mcx_helpdesk()
		ensure_custom_fields()
		if not frappe.db.has_column("HD Customer", "crm_organization"):
			raise cls.failureException("HD Customer.crm_organization was not created")
		frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 0)

	def setUp(self):
		self._search_patch = patch("frappe.utils.global_search.sync_value_in_queue")
		self._search_patch.start()
		frappe.set_user("Administrator")
		self._ensure_org()
		self._ensure_customer(CUSTOMER, None)
		self._ensure_customer(OTHER_CUSTOMER, None)

	def tearDown(self):
		self._search_patch.stop()
		frappe.set_user("Administrator")

	def test_rejects_non_string_organization(self):
		with self.assertRaises(frappe.ValidationError):
			list_organization_tickets(["!=", ""], 0)

	def test_unlinked_org_returns_empty(self):
		result = list_organization_tickets(ORG, 0)
		self.assertIsNone(result["customer"])
		self.assertEqual(result["tickets"], [])

	def test_lists_open_parent_tickets_only(self):
		from mcx_helpdesk.mcx_helpdesk.child_tickets import create_child_ticket

		frappe.db.set_value("HD Customer", CUSTOMER, "crm_organization", ORG)
		open_ticket = self._make_ticket(CUSTOMER, "Payout delay")
		closed = self._make_ticket(CUSTOMER, "Already closed")
		closed.reload()
		closed.status = "Closed"
		closed.save()
		other = self._make_ticket(OTHER_CUSTOMER, "Other member")
		child = None
		if frappe.db.has_column("HD Ticket", "parent_ticket"):
			child = create_child_ticket(open_ticket.name, "Clearing follow-up")

		result = list_organization_tickets(ORG, 0)
		self.assertEqual(result["customer"], CUSTOMER)
		names = {row["name"] for row in result["tickets"]}
		self.assertIn(open_ticket.name, names)
		self.assertNotIn(closed.name, names)
		self.assertNotIn(other.name, names)
		if child:
			self.assertNotIn(child["name"], names)

	def test_include_resolved_is_agent_only(self):
		frappe.db.set_value("HD Customer", CUSTOMER, "crm_organization", ORG)
		closed = self._make_ticket(CUSTOMER, "Resolved payout")
		closed.reload()
		closed.status = "Closed"
		closed.save()
		frappe.db.set_value("HD Ticket", closed.name, "customer", CUSTOMER, update_modified=False)
		closed.reload()
		as_agent = list_organization_tickets(ORG, 1)
		self.assertEqual(closed.customer, CUSTOMER)
		self.assertEqual(closed.status_category, "Resolved")
		self.assertIn(closed.name, {row["name"] for row in as_agent["tickets"]})

		self._ensure_sales_user()
		frappe.set_user(SALES_EMAIL)
		as_sales = list_organization_tickets(ORG, 1)
		self.assertNotIn(closed.name, {row["name"] for row in as_sales["tickets"]})

	def test_sales_user_can_list_open_tickets(self):
		frappe.db.set_value("HD Customer", CUSTOMER, "crm_organization", ORG)
		ticket = self._make_ticket(CUSTOMER, "Margin query")
		self._ensure_sales_user()
		frappe.set_user(SALES_EMAIL)
		result = list_organization_tickets(ORG, 0)
		self.assertEqual(result["customer"], CUSTOMER)
		self.assertIn(ticket.name, {row["name"] for row in result["tickets"]})
		self.assertFalse(result["can_open"])

	def test_agent_can_list_without_crm_read(self):
		frappe.db.set_value("HD Customer", CUSTOMER, "crm_organization", ORG)
		ticket = self._make_ticket(CUSTOMER, "Agent view")
		closed = self._make_ticket(CUSTOMER, "Agent closed")
		closed.reload()
		closed.status = "Closed"
		closed.save()
		frappe.db.set_value("HD Ticket", closed.name, "customer", CUSTOMER, update_modified=False)
		self._ensure_agent_user()
		frappe.set_user(AGENT_EMAIL)
		result = list_organization_tickets(ORG, 0)
		self.assertEqual(result["customer"], CUSTOMER)
		self.assertIn(ticket.name, {row["name"] for row in result["tickets"]})
		self.assertNotIn(closed.name, {row["name"] for row in result["tickets"]})
		self.assertTrue(result["can_open"])
		with_resolved = list_organization_tickets(ORG, 1)
		self.assertIn(closed.name, {row["name"] for row in with_resolved["tickets"]})

	def test_portal_user_cannot_list(self):
		from mcx_helpdesk.api.crm import get_organization_tickets

		frappe.db.set_value("HD Customer", CUSTOMER, "crm_organization", ORG)
		self._ensure_portal_user()
		frappe.set_user(PORTAL_EMAIL)
		with self.assertRaises(frappe.PermissionError):
			get_organization_tickets(ORG, 0)
		with self.assertRaises(frappe.PermissionError):
			get_organization_tickets("Missing Org That Is Not There", 0)

	def test_second_customer_cannot_take_same_org(self):
		frappe.db.set_value("HD Customer", CUSTOMER, "crm_organization", ORG)
		other = frappe.get_doc("HD Customer", OTHER_CUSTOMER)
		other.crm_organization = ORG
		with self.assertRaises(frappe.ValidationError):
			other.save()

	def _ensure_org(self):
		if frappe.db.exists("CRM Organization", ORG):
			return
		frappe.get_doc(
			{"doctype": "CRM Organization", "organization_name": ORG}
		).insert(ignore_permissions=True)

	def _ensure_customer(self, name: str, org: str | None):
		if not frappe.db.exists("HD Customer", name):
			frappe.get_doc(
				{"doctype": "HD Customer", "customer_name": name}
			).insert(ignore_permissions=True)
		frappe.db.set_value("HD Customer", name, "crm_organization", org)

	def _make_ticket(self, customer: str, subject: str):
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": subject,
				"description": subject,
				"customer": customer,
				"raised_by": "crm.link.sender@example.com",
			}
		)
		previous = getattr(frappe.flags, "initial_sync", False)
		frappe.flags.initial_sync = True
		try:
			doc.insert(ignore_permissions=True)
		finally:
			frappe.flags.initial_sync = previous
		frappe.db.set_value("HD Ticket", doc.name, "customer", customer, update_modified=False)
		doc.reload()
		return doc

	def _ensure_agent_user(self):
		if not frappe.db.exists("User", AGENT_EMAIL):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": AGENT_EMAIL,
					"first_name": "CRM",
					"last_name": "Agent",
					"send_welcome_email": 0,
					"user_type": "System User",
				}
			)
			user.append("roles", {"role": "Agent"})
			user.insert(ignore_permissions=True)
		if not frappe.db.exists("HD Agent", AGENT_EMAIL):
			frappe.get_doc(
				{
					"doctype": "HD Agent",
					"user": AGENT_EMAIL,
					"agent_name": "CRM Agent",
				}
			).insert(ignore_permissions=True)

	def _ensure_sales_user(self):
		if frappe.db.exists("User", SALES_EMAIL):
			return
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": SALES_EMAIL,
				"first_name": "CRM",
				"last_name": "Sales",
				"send_welcome_email": 0,
				"user_type": "System User",
			}
		)
		user.append("roles", {"role": "Sales User"})
		user.insert(ignore_permissions=True)

	def _ensure_portal_user(self):
		if frappe.db.exists("User", PORTAL_EMAIL):
			return
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": PORTAL_EMAIL,
				"first_name": "Portal",
				"last_name": "CrmLink",
				"send_welcome_email": 0,
				"user_type": "Website User",
			}
		)
		user.append("roles", {"role": "HD Customer"})
		user.insert(ignore_permissions=True)
