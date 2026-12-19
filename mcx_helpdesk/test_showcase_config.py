from unittest import TestCase
from unittest.mock import patch

from mcx_helpdesk import showcase_config


class TestShowcaseConfig(TestCase):
	@patch.object(showcase_config, "frappe")
	def test_requires_explicit_site_opt_in(self, framework):
		for value in (None, False, 1, "true", "false", True):
			with self.subTest(value=value):
				framework.conf = {"mcx_showcase_enabled": value}
				self.assertIs(showcase_config.showcase_enabled(), value is True)


class TestAgentWalkthrough(TestCase):
	@patch("mcx_helpdesk.api.showcase._", str)
	def test_steps_match_enabled_features(self):
		from mcx_helpdesk.api.showcase import _agent_step

		for reply, summary, title in (
			(False, False, "Triage the member request"),
			(True, False, "Draft a reply"),
			(False, True, "Summarize the ticket"),
			(True, True, "Try AI Assist"),
		):
			with self.subTest(reply=reply, summary=summary):
				step = _agent_step(None, reply, summary)
				self.assertEqual(step["title"], title)
				self.assertIsNone(step["href"])
