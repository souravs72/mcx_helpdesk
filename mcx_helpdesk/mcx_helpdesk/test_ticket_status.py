# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from mcx_helpdesk.mcx_helpdesk.ticket_status import reopen_ticket
from mcx_helpdesk.mcx_helpdesk.lifecycle_approval import request_ticket_action

REVOKED_STATUS = "Revoked"


def apply_status_with_reason(ticket, status, reason):
	if status == REVOKED_STATUS:
		return request_ticket_action(ticket, "revoke", reason, target_status=status)
	return reopen_ticket(ticket, status, reason)


PORTAL_EMAIL = "status.portal.user@example.com"


class TestTicketStatusReason(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		from mcx_helpdesk.setup.install import (
			ensure_custom_fields,
			ensure_revoked_status,
		)
		from mcx_helpdesk.setup.sync import sync_mcx_helpdesk

		sync_mcx_helpdesk()
		ensure_custom_fields()
		ensure_revoked_status()
		if not frappe.db.exists("HD Ticket Status", REVOKED_STATUS):
			raise cls.failureException("HD Ticket Status Revoked was not created")
		frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 0)

	def setUp(self):
		self._search_patch = patch("frappe.utils.global_search.sync_value_in_queue")
		self._search_patch.start()
		frappe.set_user("Administrator")

	def tearDown(self):
		self._search_patch.stop()
		frappe.set_user("Administrator")

	def _make_ticket(self, subject="Status ticket", **kwargs):
		doc = frappe.get_doc(
			{
				"doctype": "HD Ticket",
				"subject": subject,
				"description": kwargs.pop("description", "Status description"),
				"raised_by": kwargs.pop("raised_by", "status.sender@example.com"),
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

	def test_revoke_requires_reason_and_comments(self):
		ticket = self._make_ticket()
		result = apply_status_with_reason(ticket.name, REVOKED_STATUS, "Duplicate filing")
		self.assertEqual(result["status"], REVOKED_STATUS)
		saved = frappe.get_doc("HD Ticket", ticket.name)
		self.assertEqual(saved.status, REVOKED_STATUS)
		self.assertEqual(saved.status_category, "Resolved")
		self.assertEqual(saved.mcx_status_reason, "Duplicate filing")
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "HD Ticket", "reference_name": ticket.name},
			fields=["content"],
		)
		self.assertTrue(any("Duplicate filing" in (c.content or "") for c in comments))

	def test_empty_reason_is_rejected(self):
		ticket = self._make_ticket()
		with self.assertRaises(frappe.ValidationError):
			apply_status_with_reason(ticket.name, REVOKED_STATUS, "   ")

	def test_non_string_reason_is_rejected(self):
		ticket = self._make_ticket()
		with self.assertRaises(frappe.ValidationError):
			apply_status_with_reason(ticket.name, REVOKED_STATUS, ["!=", ""])

	def test_set_value_to_revoked_without_reason_fails(self):
		ticket = self._make_ticket()
		ticket.status = REVOKED_STATUS
		with self.assertRaises(frappe.ValidationError):
			ticket.save()

	def test_reopen_requires_reason(self):
		ticket = self._make_ticket()
		apply_status_with_reason(ticket.name, REVOKED_STATUS, "Closed in error")
		reopened = apply_status_with_reason(ticket.name, "Open", "Member still blocked")
		self.assertEqual(reopened["status"], "Open")
		saved = frappe.get_doc("HD Ticket", ticket.name)
		self.assertEqual(saved.status_category, "Open")
		self.assertEqual(saved.mcx_status_reason, "Member still blocked")

	def test_set_value_reopen_without_reason_fails(self):
		ticket = self._make_ticket()
		apply_status_with_reason(ticket.name, REVOKED_STATUS, "Wrong queue")
		ticket.reload()
		ticket.status = "Open"
		with self.assertRaises(frappe.ValidationError):
			ticket.save()

	def test_inbound_reopen_skips_reason(self):
		ticket = self._make_ticket()
		apply_status_with_reason(ticket.name, REVOKED_STATUS, "Waiting on member")
		ticket.reload()
		ticket.status = "Open"
		ticket.flags.customer_reply_reopen = True
		ticket.save()
		self.assertEqual(ticket.status_category, "Open")

	def test_close_without_reason_rejected(self):
		ticket = self._make_ticket()
		ticket.reload()
		ticket.status = "Closed"
		with self.assertRaises(frappe.ValidationError):
			ticket.save()

	def test_requester_can_confirm_portal_close_with_agent_approval_enabled(self):
		from frappe.client import set_value

		self._ensure_portal_user()
		ticket = self._make_ticket(raised_by=PORTAL_EMAIL, via_customer_portal=1)
		frappe.set_user(PORTAL_EMAIL)
		with patch(
			"mcx_helpdesk.mcx_helpdesk.lifecycle_approval._approval_required", return_value=True
		), patch("mcx_helpdesk.mcx_helpdesk.ticket_status.frappe.enqueue") as enqueue:
			set_value("HD Ticket", ticket.name, "status", "Closed")

		self.assertEqual(frappe.db.get_value("HD Ticket", ticket.name, "status"), "Closed")
		mail_jobs = [job for job in enqueue.call_args_list if job.args == ("frappe.sendmail",)]
		self.assertEqual(len(mail_jobs), 1)
		self.assertEqual(mail_jobs[0].kwargs["recipients"], [PORTAL_EMAIL])
		self.assertTrue(mail_jobs[0].kwargs["enqueue_after_commit"])

	def test_portal_user_cannot_close_another_requesters_ticket(self):
		from frappe.client import set_value

		self._ensure_portal_user()
		ticket = self._make_ticket()
		frappe.set_user(PORTAL_EMAIL)
		with self.assertRaises(frappe.PermissionError):
			set_value("HD Ticket", ticket.name, "status", "Closed")

	def test_portal_user_cannot_revoke(self):
		from mcx_helpdesk.api.ticket_status import apply_status

		self._ensure_portal_user()
		ticket = self._make_ticket(raised_by=PORTAL_EMAIL)
		frappe.set_user(PORTAL_EMAIL)
		with self.assertRaises(frappe.PermissionError):
			apply_status(ticket.name, REVOKED_STATUS, "I changed my mind")

	def test_direct_save_with_reason_writes_comment(self):
		ticket = self._make_ticket()
		ticket.reload()
		ticket.status = REVOKED_STATUS
		ticket.mcx_status_reason = "Direct save"
		ticket.save()
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "HD Ticket", "reference_name": ticket.name},
			fields=["content"],
		)
		self.assertTrue(any("Direct save" in (c.content or "") for c in comments))

	def test_system_flag_cannot_skip_revoke_reason(self):
		ticket = self._make_ticket()
		ticket.status = REVOKED_STATUS
		ticket.flags.customer_reply_reopen = True
		with self.assertRaises(frappe.ValidationError):
			ticket.save()

	def test_status_reason_field_is_agent_only(self):
		permlevel = frappe.db.get_value(
			"Custom Field", "HD Ticket-mcx_status_reason", "permlevel"
		)
		self.assertEqual(int(permlevel or 0), 8)

	def test_reason_html_is_escaped_in_comment(self):
		ticket = self._make_ticket()
		apply_status_with_reason(ticket.name, REVOKED_STATUS, "<script>x</script>")
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "HD Ticket", "reference_name": ticket.name},
			fields=["content"],
		)
		bodies = [c.content or "" for c in comments]
		self.assertTrue(any("&lt;script&gt;" in body for body in bodies))
		self.assertFalse(any("<script>" in body for body in bodies))

	def test_revoke_blocked_by_open_children(self):
		from mcx_helpdesk.mcx_helpdesk.child_tickets import create_child_ticket

		if not frappe.db.has_column("HD Ticket", "parent_ticket"):
			self.skipTest("parent_ticket is not installed")
		parent = self._make_ticket()
		child = create_child_ticket(parent.name, "Internal follow-up")
		with self.assertRaises(frappe.ValidationError):
			apply_status_with_reason(parent.name, REVOKED_STATUS, "Outside exchange scope")
		self.assertEqual(
			frappe.db.get_value("HD Ticket", child["name"], "status_category"),
			"Open",
		)

	def _ensure_portal_user(self):
		if frappe.db.exists("User", PORTAL_EMAIL):
			return
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": PORTAL_EMAIL,
				"first_name": "Portal",
				"last_name": "StatusTest",
				"send_welcome_email": 0,
				"user_type": "Website User",
			}
		)
		user.append("roles", {"role": "HD Customer"})
		user.insert(ignore_permissions=True)
