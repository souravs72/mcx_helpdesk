# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

import unittest
from datetime import date, datetime, time, timedelta

from mcx_helpdesk.mcx_helpdesk.business_calendar import business_seconds_between


class TestBusinessCalendar(unittest.TestCase):
	def setUp(self):
		self.hours = {
			"Monday": [(time(10), time(12)), (time(13), time(18))],
			"Friday": [(time(10), time(18))],
		}

	def test_crosses_weekend_using_only_working_time(self):
		elapsed = business_seconds_between(
			datetime(2026, 12, 18, 17),
			datetime(2026, 12, 21, 10),
			self.hours,
			set(),
		)
		self.assertEqual(elapsed, 3600)

	def test_excludes_break_and_holiday(self):
		elapsed = business_seconds_between(
			datetime(2026, 12, 18, 17),
			datetime(2026, 12, 21, 14),
			self.hours,
			{date(2026, 12, 21)},
		)
		self.assertEqual(elapsed, 3600)

	def test_counts_partial_intervals(self):
		self.assertEqual(
			business_seconds_between(
				datetime(2026, 12, 21, 11, 30),
				datetime(2026, 12, 21, 13, 30),
				self.hours,
				set(),
			),
			3600,
		)

	def test_accepts_native_duration_values(self):
		self.assertEqual(
			business_seconds_between(
				datetime(2026, 12, 21, 10),
				datetime(2026, 12, 21, 11),
				{"Monday": [(timedelta(hours=10), timedelta(hours=18))]},
				set(),
			),
			3600,
		)

	def test_string_intervals_are_supported(self):
		self.assertEqual(
			business_seconds_between(
				datetime(2026, 12, 21, 10),
				datetime(2026, 12, 21, 11),
				{"Monday": [("10:00:00", "18:00:00")]},
				set(),
			),
			3600,
		)

	def test_negative_range_is_zero(self):
		self.assertEqual(
			business_seconds_between(datetime(2026, 12, 22), datetime(2026, 12, 21), self.hours, set()),
			0,
		)


if __name__ == "__main__":
	unittest.main()
