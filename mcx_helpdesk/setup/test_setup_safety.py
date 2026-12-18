from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from mcx_helpdesk.setup import demo, sync


class TestSetupSafety(TestCase):
	configuration_steps = (
		"ensure_custom_fields",
		"ensure_custom_field_metadata",
		"ensure_labels",
		"ensure_issue_types",
		"ensure_sub_issue_types",
		"ensure_ticket_template_field",
		"ensure_sub_issue_field_dependency",
		"ensure_dashboard_labels",
		"ensure_hd_notification_permissions",
		"ensure_escalation_setup",
		"ensure_revoked_status",
		"ensure_lifecycle_settings",
		"ensure_automation_setup",
		"ensure_classification_setup",
	)

	demo_policy_steps = ("ensure_default_sla", "configure_hd_settings", "ensure_faq_setup")

	def call_setup(self, setup, installed_apps=("helpdesk",), config=None):
		with ExitStack() as stack:
			frappe = stack.enter_context(patch.object(sync, "frappe"))
			frappe.get_installed_apps.return_value = installed_apps
			stack.enter_context(patch.object(demo, "frappe", SimpleNamespace(local=SimpleNamespace(conf=config or {}))))
			stack.enter_context(patch("mcx_helpdesk.setup.lifecycle.ensure_lifecycle_settings"))
			seed = stack.enter_context(patch.object(demo, "setup_demo_agents_and_teams"))
			stack.enter_context(patch.object(sync, "_clear_caches"))
			steps = {
				name: stack.enter_context(patch.object(sync, name)) for name in (*self.configuration_steps, *self.demo_policy_steps)
			}
			cleanup = stack.enter_context(patch.object(sync, "cleanup_helpdesk_data", create=True))
			disable_teams = stack.enter_context(patch.object(sync, "disable_legacy_teams", create=True))
			grant_reports = stack.enter_context(patch.object(sync, "ensure_helpdesk_report_roles", create=True))
			rewire = stack.enter_context(patch.object(sync, "configure_email_account", create=True))
			setup()
			return frappe, seed, steps, cleanup, disable_teams, rewire, grant_reports

	def test_install_and_migrate_preserve_existing_helpdesk_data(self):
		for setup in (sync.after_install, sync.after_migrate):
			with self.subTest(setup=setup.__name__):
				frappe, _, steps, *side_effects = self.call_setup(setup)
				for operation in (*side_effects, frappe.db.commit):
					with self.subTest(operation=str(operation)):
						operation.assert_not_called()
				for name in self.configuration_steps:
					steps[name].assert_called_once_with()
				for name in self.demo_policy_steps:
					with self.subTest(policy=name):
						steps[name].assert_not_called()

	def test_sync_requires_helpdesk(self):
		_, _, steps, *_ = self.call_setup(sync.after_migrate, installed_apps=())
		for step in steps.values():
			step.assert_not_called()

	def test_install_requires_explicit_demo_opt_in(self):
		for config, expected_calls in (
			({}, 0),
			({"mcx_helpdesk_demo_mode": False}, 0),
			({"mcx_helpdesk_demo_mode": "false"}, 0),
			({"mcx_helpdesk_demo_mode": True}, 1),
		):
			with self.subTest(config=config):
				_, seed, steps, *_ = self.call_setup(sync.after_install, config=config)
				self.assertEqual(seed.call_count, expected_calls)
				for name in self.demo_policy_steps:
					self.assertEqual(steps[name].call_count, expected_calls)

	def test_migrate_does_not_reseed_opted_in_sites(self):
		_, seed, *_ = self.call_setup(sync.after_migrate, config={"mcx_helpdesk_demo_mode": True})
		seed.assert_not_called()
