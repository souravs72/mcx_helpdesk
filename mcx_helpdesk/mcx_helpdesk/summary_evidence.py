"""Select verbatim ticket excerpts. Model prose is never used as ticket history."""

import re


def excerpts(messages: list[str], limit: int = 6000) -> list[str]:
	"""Keep the opening issue and latest messages without clipping individual sentences."""
	if not messages:
		return []

	def sentences(text):
		return re.split(r"(?<=[.!?])\s+", " ".join(text.split()))

	# Reserve half the budget for recent activity when there are updates.
	opening_budget = limit // 2 if len(messages) > 1 else limit
	opening = []
	recent = []
	seen = set()
	for sentence in sentences(messages[0]):
		if sentence and sentence not in seen and len(sentence) <= opening_budget:
			opening.append(sentence)
			seen.add(sentence)
			limit -= len(sentence)
			opening_budget -= len(sentence)
			if len(opening) == 40:
				break
	for message in reversed(messages[1:]):
		for sentence in reversed(sentences(message)):
			if sentence and sentence not in seen and len(sentence) <= limit:
				recent.append(sentence)
				seen.add(sentence)
				limit -= len(sentence)
				if len(recent) == 40:
					return opening + recent[::-1]
	return opening + recent[::-1]


def select_summary(lines: list[str], selection: dict) -> dict:
	"""Only validated source IDs may cross the provider boundary."""
	if not isinstance(selection, dict):
		raise ValueError("Invalid summary selection")

	def resolve(key: str) -> list[str]:
		ids = selection.get(key)
		if not isinstance(ids, list) or len(ids) > 4:
			raise ValueError("Invalid selection size")
		if any(type(i) is not int or not 1 <= i <= len(lines) for i in ids):
			raise ValueError("Unknown source")
		return [lines[i - 1] for i in sorted(set(ids))]

	pending = resolve("pending")
	facts = [line for line in resolve("issue") if line not in pending]
	if not facts and not pending:
		raise ValueError("No evidence selected")
	return {"summary": "\n".join(facts), "next_steps": pending}
