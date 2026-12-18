# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from mcx_helpdesk.mcx_helpdesk.customer_onboarding import (
	_customer_name_from_domain,
	_ensure_contact,
	_ensure_hd_customer,
	_ensure_website_user,
	_provision_ticket_sender,
	get_website_user_home_page,
)


class TestCustomerOnboarding(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		from mcx_helpdesk.setup.sync import sync_mcx_helpdesk

		sync_mcx_helpdesk()

	def setUp(self):
		self.test_email = "portal.new.sender@newbroker.example"
		self._cleanup(self.test_email)
		self._search_patch = patch("frappe.utils.global_search.sync_value_in_queue")
		self._search_patch.start()

	def tearDown(self):
		self._search_patch.stop()
		self._cleanup(self.test_email)

	def _cleanup(self, email: str):
		domain = email.split("@", 1)[1]
		customer = frappe.db.get_value("HD Customer", {"domain": domain}, "name")
		if customer and frappe.db.exists("HD Customer", customer):
			frappe.delete_doc("HD Customer", customer, force=True, ignore_permissions=True)
		contact = frappe.db.get_value("Contact", {"email_id": email}, "name")
		if contact:
			frappe.delete_doc("Contact", contact, force=True, ignore_permissions=True)
		if frappe.db.exists("User", email):
			frappe.delete_doc("User", email, force=True, ignore_permissions=True)

	def test_customer_name_from_domain(self):
		self.assertEqual(_customer_name_from_domain("alphabrokers.com"), "Alphabrokers")

	def test_ensure_hd_customer_creates_record(self):
		name = _ensure_hd_customer("user@newbroker.example")
		self.assertTrue(name)
		self.assertTrue(frappe.db.exists("HD Customer", name))
		self.assertEqual(
			frappe.db.get_value("HD Customer", name, "domain"),
			"newbroker.example",
		)

	def test_ensure_contact_links_customer(self):
		customer = _ensure_hd_customer("user@newbroker.example")
		contact = _ensure_contact("user@newbroker.example", customer)
		links = frappe.get_all(
			"Dynamic Link",
			filters={
				"parenttype": "Contact",
				"parent": contact,
				"link_doctype": "HD Customer",
				"link_name": customer,
			},
		)
		self.assertEqual(len(links), 1)

	def test_ensure_website_user_is_idempotent(self):
		self.assertTrue(_ensure_website_user(self.test_email))
		self.assertFalse(_ensure_website_user(self.test_email))
		user = frappe.get_doc("User", self.test_email)
		self.assertEqual(user.user_type, "Website User")

	def test_provision_ticket_sender(self):
		with patch("mcx_helpdesk.mcx_helpdesk.customer_onboarding._send_portal_invite"):
			doc = frappe._dict(
				name="TEST-ONBOARD-1",
				subject="Portal access issue from email",
				customer=None,
				contact=None,
				via_customer_portal=0,
			)
			_provision_ticket_sender(doc, self.test_email)

		self.assertTrue(frappe.db.get_value("Contact", {"email_id": self.test_email}, "name"))
		self.assertTrue(frappe.db.get_value("HD Customer", {"domain": "newbroker.example"}, "name"))
		self.assertTrue(frappe.db.exists("User", self.test_email))

	def test_get_website_user_home_page_for_customer(self):
		self.assertEqual(get_website_user_home_page(self.test_email), "/helpdesk/my-tickets")

	def test_get_website_user_home_page_for_agent(self):
		if not frappe.db.exists("HD Agent", "mcx.it.agent@demo.com"):
			self.skipTest("Demo agent not installed")
		self.assertIsNone(get_website_user_home_page("mcx.it.agent@demo.com"))
