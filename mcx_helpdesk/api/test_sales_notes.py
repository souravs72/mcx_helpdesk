# Copyright (c) 2026, Ascra Technologies LLP and contributors

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import frappe

from mcx_helpdesk.api import sales_notes


class TestSalesNotes(TestCase):
	@patch.object(sales_notes, "list_ticket_notes")
	@patch.object(sales_notes, "require_sales_owner_ticket")
	def test_ownership_is_checked_before_history(self, require_owner, history):
		require_owner.side_effect = frappe.PermissionError
		with self.assertRaises(frappe.PermissionError):
			sales_notes.get_note_dialog("unassigned")
		history.assert_not_called()

	@patch.object(sales_notes, "list_ticket_notes")
	@patch.object(sales_notes, "require_sales_owner_ticket")
	@patch.object(frappe, "has_permission")
	def test_note_action_requires_open_ticket_and_create_permission(self, permission, owner, history):
		history.return_value = [{"content": "Follow up"}]
		for status, create, expected in [
			("Open", True, True),
			("Open", False, False),
			("Resolved", True, False),
			("Resolved", False, False),
		]:
			with self.subTest(status=status, create=create):
				owner.return_value = SimpleNamespace(status_category=status)
				permission.return_value = create
				result = sales_notes.get_note_dialog("example")
				self.assertEqual(result["can_add"], expected)
				self.assertEqual(result["notes"], history.return_value)
		permission.assert_called_with("MCX Sales Ticket Note", "create")
