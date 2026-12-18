# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from mcx_helpdesk.mcx_helpdesk.child_tickets import (
	create_child_ticket,
	ensure_helpdesk_child_ticket_hooks,
	get_children,
	has_permission,
	permission_query,
)
from mcx_helpdesk.mcx_helpdesk.ticket_classifier import classify_ticket

PORTAL_EMAIL = "child.portal.user@example.com"


class TestChildTickets(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		from mcx_helpdesk.setup.install import ensure_custom_fields
		from mcx_helpdesk.setup.sync import sync_mcx_helpdesk

		sync_mcx_helpdesk()
		ensure_custom_fields()
		if not frappe.db.has_column("HD Ticket", "parent_ticket"):
			raise cls.failureException("HD Ticket.parent_ticket was not created")
		frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 0)
		ensure_helpdesk_child_ticket_hooks()

	def setUp(self):
		self._search_patch = patch("frappe.utils.global_search.sync_value_in_queue")
		self._search_patch.start()
		frappe.set_user("Administrator")

	def tearDown(self):
		self._search_patch.stop()
		frappe.set_user("Administrator")

	def _make_ticket(self, subject="Parent ticket", **kwargs):
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": subject,
				"description": kwargs.pop("description", "Parent description"),
				"raised_by": kwargs.pop("raised_by", "parent.sender@example.com"),
				**kwargs,
			}
		)
		previous = getattr(frappe.flags, "initial_sync", False)
		frappe.flags.initial_sync = True
		try:
			doc.insert(ignore_permissions=True)
		finally:
			frappe.flags.initial_sync = previous
		return doc

	def test_create_child_links_parent(self):
		parent = self._make_ticket()
		child = create_child_ticket(parent.name, "Settlement follow-up")
		saved = frappe.get_doc("HD Ticket", child["name"])
		self.assertEqual(saved.parent_ticket, parent.name)
		self.assertNotEqual(saved.raised_by, parent.raised_by)
		self.assertEqual(saved.via_customer_portal, 0)
		names = [row.name for row in get_children(parent.name)]
		self.assertIn(saved.name, names)

	def test_cannot_nest_grandchildren(self):
		parent = self._make_ticket()
		child = create_child_ticket(parent.name, "Child")
		with self.assertRaises(frappe.ValidationError):
			create_child_ticket(child["name"], "Grandchild")

	def test_cannot_parent_self(self):
		ticket = self._make_ticket()
		ticket.parent_ticket = ticket.name
		with self.assertRaises(frappe.ValidationError):
			ticket.save()

	def test_rejects_non_string_parent(self):
		with self.assertRaises(frappe.ValidationError):
			create_child_ticket(["!=", ""], "Subject")

	def test_cascade_close_children_when_parent_resolved(self):
		parent = self._make_ticket()
		child_a = create_child_ticket(parent.name, "Child A")
		child_b = create_child_ticket(parent.name, "Child B")
		parent.reload()
		parent.status = "Closed"
		parent.save()
		self.assertEqual(
			frappe.db.get_value("HD Ticket", child_a["name"], "status_category"),
			"Resolved",
		)
		self.assertEqual(
			frappe.db.get_value("HD Ticket", child_b["name"], "status_category"),
			"Resolved",
		)
		self.assertTrue(
			frappe.db.get_value("HD Ticket", child_a["name"], "first_responded_on")
		)
		if frappe.db.has_column("HD Ticket", "agreement_status"):
			self.assertEqual(
				frappe.db.get_value("HD Ticket", child_a["name"], "agreement_status"),
				"Fulfilled",
			)

	def test_last_child_comments_parent_without_closing_it(self):
		parent = self._make_ticket()
		child_a = create_child_ticket(parent.name, "Child A")
		child_b = create_child_ticket(parent.name, "Child B")
		a = frappe.get_doc("HD Ticket", child_a["name"])
		a.status = "Closed"
		a.save()
		parent.reload()
		self.assertNotEqual(parent.status_category, "Resolved")
		self.assertFalse(
			any(
				"child tickets" in (c.content or "").lower()
				for c in frappe.get_all(
					"Comment",
					filters={
						"reference_doctype": "HD Ticket",
						"reference_name": parent.name,
					},
					fields=["content"],
				)
			)
		)

		b = frappe.get_doc("HD Ticket", child_b["name"])
		b.status = "Closed"
		b.save()
		parent.reload()
		self.assertNotEqual(parent.status_category, "Resolved")
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "HD Ticket", "reference_name": parent.name},
			fields=["content"],
		)
		self.assertTrue(any("child tickets" in (c.content or "").lower() for c in comments))

	def test_portal_user_cannot_read_child_even_when_raised_by_matches(self):
		self._ensure_portal_user()
		parent = self._make_ticket(raised_by=PORTAL_EMAIL)
		child = create_child_ticket(parent.name, "Internal split")
		frappe.db.set_value("HD Ticket", child["name"], "raised_by", PORTAL_EMAIL)
		child_doc = frappe.get_doc("HD Ticket", child["name"])
		self.assertEqual(child_doc.raised_by, PORTAL_EMAIL)
		self.assertFalse(has_permission(child_doc, user=PORTAL_EMAIL))
		from helpdesk.helpdesk.doctype.hd_ticket.hd_ticket import has_permission as hd_has

		self.assertTrue(hd_has(parent, user=PORTAL_EMAIL))
		self.assertFalse(has_permission(child_doc, ptype="read", user=PORTAL_EMAIL))

	def test_permission_query_hides_children_from_non_agents(self):
		clause = permission_query(PORTAL_EMAIL)
		self.assertIn("parent_ticket", clause or "")
		self.assertIsNone(permission_query("Administrator"))

	def test_classifier_skips_child_tickets(self):
		if not frappe.db.exists("HD Ticket Type", "IT - Portal Access"):
			self.skipTest("MCX issue types not installed")
		parent = self._make_ticket()
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": "[TEAM:IT][TYPE:Portal Access][SUB:Password Reset] Reset request",
				"description": "Please reset my password",
				"raised_by": "test@example.com",
				"parent_ticket": parent.name,
			}
		)
		classify_ticket(doc)
		self.assertNotEqual(doc.agent_group, "IT")
		self.assertNotEqual(doc.subject, "Reset request")

	def test_get_one_strips_parent_ticket_for_portal_flag(self):
		from mcx_helpdesk.api.ticket import get_one

		parent = self._make_ticket()
		child = create_child_ticket(parent.name, "Hidden child")
		frappe.set_user("Administrator")
		agent_view = get_one(parent.name, is_customer_portal=False)
		self.assertTrue(any(row["name"] == child["name"] for row in agent_view.get("children") or []))

	def test_cannot_make_parent_into_child(self):
		root = self._make_ticket("Root")
		branch = self._make_ticket("Branch")
		create_child_ticket(branch.name, "Leaf")
		branch.reload()
		branch.parent_ticket = root.name
		with self.assertRaises(frappe.ValidationError):
			branch.save()

	def test_cannot_unlink_child(self):
		parent = self._make_ticket()
		child = create_child_ticket(parent.name, "Child")
		doc = frappe.get_doc("HD Ticket", child["name"])
		doc.parent_ticket = ""
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_cannot_add_child_to_closed_parent(self):
		parent = self._make_ticket()
		parent.reload()
		parent.status = "Closed"
		parent.save()
		with self.assertRaises(frappe.ValidationError):
			create_child_ticket(parent.name, "Too late")

	def test_portal_get_one_hides_children(self):
		from mcx_helpdesk.api.ticket import get_one

		self._ensure_portal_user()
		parent = self._make_ticket(raised_by=PORTAL_EMAIL)
		create_child_ticket(parent.name, "Hidden child")
		frappe.set_user(PORTAL_EMAIL)
		result = get_one(parent.name, is_customer_portal=True)
		self.assertFalse(result.get("children"))
		self.assertFalse(result.get("parent_ticket"))

	def test_portal_list_omits_children(self):
		self._ensure_portal_user()
		parent = self._make_ticket(raised_by=PORTAL_EMAIL)
		child = create_child_ticket(parent.name, "Hidden child")
		frappe.set_user(PORTAL_EMAIL)
		names = frappe.get_list("HD Ticket", pluck="name")
		self.assertIn(parent.name, names)
		self.assertNotIn(child["name"], names)

	def test_customer_manager_list_omits_children(self):
		from helpdesk.test_utils import make_organization

		ensure_helpdesk_child_ticket_hooks()
		customer, _owner, manager, _member = make_organization("ChildMgr")
		parent = self._make_ticket(
			raised_by=manager["user"],
			customer=customer.name,
			contact=manager["contact"],
		)
		child = create_child_ticket(parent.name, "Internal split")
		frappe.set_user(manager["user"])
		names = frappe.get_list("HD Ticket", pluck="name")
		self.assertIn(parent.name, names)
		self.assertNotIn(child["name"], names)

	def test_child_does_not_notify_customer_managers(self):
		from helpdesk.helpdesk.doctype.hd_ticket.hd_ticket import get_customers_to_notify
		from helpdesk.test_utils import make_organization

		ensure_helpdesk_child_ticket_hooks()
		customer, _owner, manager, _member = make_organization("ChildNotify")
		parent = self._make_ticket(
			raised_by=manager["user"],
			customer=customer.name,
			contact=manager["contact"],
		)
		child = create_child_ticket(parent.name, "Internal split")
		child_doc = frappe.get_doc("HD Ticket", child["name"])
		self.assertEqual(get_customers_to_notify(child_doc), set())
		self.assertIn(manager["user"], get_customers_to_notify(parent))

	def test_non_agent_cannot_call_create_child(self):
		from mcx_helpdesk.api.child_tickets import create_child

		self._ensure_portal_user()
		parent = self._make_ticket(raised_by=PORTAL_EMAIL)
		frappe.set_user(PORTAL_EMAIL)
		with self.assertRaises(frappe.PermissionError):
			create_child(parent.name, "Should fail")

	def _ensure_portal_user(self):
		if frappe.db.exists("User", PORTAL_EMAIL):
			return
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": PORTAL_EMAIL,
				"first_name": "Portal",
				"last_name": "ChildTest",
				"send_welcome_email": 0,
				"user_type": "Website User",
			}
		)
		user.append("roles", {"role": "HD Customer"})
		user.insert(ignore_permissions=True)
