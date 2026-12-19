from unittest import TestCase

from mcx_helpdesk.mcx_helpdesk.summary_evidence import excerpts, select_summary


class TestSummaryEvidence(TestCase):
	def test_pending_wins_and_model_prose_cannot_enter_history(self):
		lines = excerpts(["Login failed. Ask for the time.", "Login failed. Ask for the time."])
		result = select_summary(lines, {
			"issue": [2, 1, 1], "pending": [2], "summary": "The customer was contacted.",
		})
		self.assertEqual(result, {"summary": "Login failed.", "next_steps": ["Ask for the time."]})

	def test_rejects_invalid_selection(self):
		for bad in ([], {}, {"issue": [], "pending": []}, *(
			{"issue": [invalid], "pending": []} for invalid in (-1, 0, 2, None, True, "1", 1.0)
		), {"issue": [1] * 5, "pending": []}):
			with self.subTest(selection=bad), self.assertRaises(ValueError):
				select_summary(["Please call."], bad)

	def test_preserves_condition_and_negation(self):
		lines = excerpts(["If approved, call tomorrow. No callback has been made."])
		self.assertEqual(select_summary(lines, {"issue": [2], "pending": [1]}), {
			"summary": "No callback has been made.", "next_steps": ["If approved, call tomorrow."]})
		self.assertEqual(select_summary(lines, {"issue": [], "pending": [1]})["summary"], "")

	def test_budget_and_chronology(self):
		self.assertEqual(excerpts([]), [])
		self.assertEqual(excerpts(["", " "]), [])
		self.assertEqual(excerpts(["Error. Error.", "Older message.", "No fix yet."], 18),
			["Error.", "No fix yet."])
		many = " ".join(f"Sentence {i}." for i in range(100))
		lines = excerpts([many, many])
		self.assertEqual(len(lines), 80)
		self.assertEqual(lines[40:], [f"Sentence {i}." for i in range(60, 100)])
