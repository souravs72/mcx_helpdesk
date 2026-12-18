# Copyright (c) 2026, Ascra Technologies LLP and contributors

from unittest import TestCase
from unittest.mock import patch

from mcx_helpdesk.api import workspace


class TestWorkspace(TestCase):
	@patch.object(workspace, "frappe")
	def test_member_has_no_staff_directory(self, framework):
		framework.get_roles.return_value = ["HD Customer"]
		self.assertEqual(workspace.get_directory(), {"internal": False})
		framework.get_all.assert_not_called()

	@patch.object(workspace, "frappe")
	def test_website_user_with_internal_role_has_no_directory(self, framework):
		framework.get_roles.return_value = ["Sales User"]
		framework.get_cached_value.return_value = "Website User"
		self.assertEqual(workspace.get_directory(), {"internal": False})

	@patch.object(workspace, "_", str)
	@patch.object(workspace, "get_mis_catalogue")
	@patch.object(workspace, "get_role_hub")
	@patch.object(workspace, "frappe")
	def test_directory_uses_native_read_and_report_permissions(self, framework, hub, catalogue):
		from types import SimpleNamespace

		framework.get_roles.return_value = ["Agent"]
		framework.get_cached_value.return_value = "System User"
		hub.return_value = {"walkthrough": None, "sections": []}
		framework.get_all.return_value = [
			SimpleNamespace(name="MCX Problem", issingle=0),
			SimpleNamespace(name="MCX AI Settings", issingle=1),
		]
		framework.has_permission.side_effect = [True, False]
		framework.scrub.return_value = "mcx_problem"
		catalogue.return_value = [{"available": True}, {"available": False}]
		data = workspace.get_directory()
		self.assertEqual(framework.get_all.call_args.kwargs["filters"]["istable"], 0)
		self.assertEqual([row["slug"] for row in data["records"]], ["mcx-problem"])
		self.assertEqual(data["reports"], [{"available": True}])

	@patch.object(workspace, "get_mis_catalogue")
	@patch.object(workspace, "get_role_hub")
	@patch.object(workspace, "frappe")
	def test_report_builder_access_does_not_grant_mis(self, framework, hub, catalogue):
		framework.get_roles.return_value = ["Report Manager"]
		framework.get_cached_value.return_value = "System User"
		hub.return_value = {"walkthrough": None, "sections": [{"items": [{"href": "/app/report"}]}]}
		data = workspace.get_directory()
		self.assertEqual(data["links"], ["/app/report"])
		self.assertEqual(data["reports"], [])
		catalogue.assert_not_called()
