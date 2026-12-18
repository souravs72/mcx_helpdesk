# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Pure working-calendar arithmetic shared by SLA escalation logic."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from datetime import date, datetime, time, timedelta

TimeValue = time | timedelta | str
WorkingHours = Mapping[str, Sequence[tuple[TimeValue, TimeValue]]]


def business_seconds_between(
	start: datetime,
	end: datetime,
	working_hours: WorkingHours,
	holidays: Collection[date],
) -> int:
	"""Return overlapping scheduled seconds, excluding holidays and closed hours."""
	if end <= start:
		return 0

	total_seconds = 0
	day = start.date()
	while day <= end.date():
		if day not in holidays:
			for opens, closes in working_hours.get(day.strftime("%A"), ()):
				span_start = datetime.combine(day, _as_time(opens))
				span_end = datetime.combine(day, _as_time(closes))
				overlap_start = max(start, span_start)
				overlap_end = min(end, span_end)
				if overlap_end > overlap_start:
					total_seconds += int((overlap_end - overlap_start).total_seconds())
		day += timedelta(days=1)
	return total_seconds


def _as_time(value: TimeValue) -> time:
	if isinstance(value, time):
		return value
	if isinstance(value, timedelta):
		return (datetime.min + value).time()
	return time.fromisoformat(value)
