# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Pure escalation level transitions shared by scheduler and acceptance checks."""


def next_escalation_level(current_level: int, maximum_level: int = 5) -> int | None:
	"""Return the next level, or None once the configured maximum is reached."""
	if current_level < 0:
		raise ValueError("Current escalation level cannot be negative.")
	if maximum_level < 1:
		raise ValueError("Maximum escalation level must be positive.")
	if current_level >= maximum_level:
		return None
	return current_level + 1
