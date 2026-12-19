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
