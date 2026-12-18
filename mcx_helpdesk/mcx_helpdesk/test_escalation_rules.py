# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import unittest

from mcx_helpdesk.mcx_helpdesk.escalation_rules import next_escalation_level


class TestEscalationRules(unittest.TestCase):
	def test_advances_exactly_one_level_until_l5(self):
		level = 0
		observed = []
		while (level := next_escalation_level(level)) is not None:
			observed.append(level)
		self.assertEqual(observed, [1, 2, 3, 4, 5])

	def test_custom_maximum_is_respected(self):
		self.assertEqual(next_escalation_level(2, maximum_level=3), 3)
		self.assertIsNone(next_escalation_level(3, maximum_level=3))

	def test_invalid_levels_are_rejected(self):
		for current, maximum in ((-1, 5), (0, 0)):
			with self.subTest(current=current, maximum=maximum), self.assertRaises(ValueError):
				next_escalation_level(current, maximum)


if __name__ == "__main__":
	unittest.main()
