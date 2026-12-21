from unittest import TestCase

from mcx_helpdesk.setup.demo_branding import assignment_message


class TestDemoBranding(TestCase):
	raw = (
		"Subject: Administrator assigned a new task HD Ticket [MCX SHOWCASE] Practice\r\n"
		"X-Frappe-Site: https://demo.test\r\n"
		'Content-Type: multipart/alternative; boundary="fixture"\r\n\r\n'
		"--fixture\r\nContent-Type: text/plain\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n"
		"Frappe (https://demo.test)\r\n\r\nAssignment Update on 0001\r\n"
		"--fixture\r\nContent-Type: text/html\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n"
		'<span valign=3D"middle">Frappe</span>\r\n<p>Keep Frappe here</p>\r\n--fixture--\r\n'
	)

	def test_only_mastheads_change(self):
		new = assignment_message(self.raw, "MCX Helpdesk")
		self.assertEqual(new.count("MCX Helpdesk"), 2)
		self.assertEqual(new.replace("MCX Helpdesk", "Frappe"), self.raw)
		self.assertIn("Keep Frappe here", new)
		self.assertIn("X-Frappe-Site", new)
		self.assertEqual(assignment_message(new, "MCX Helpdesk"), new)

	def test_skip_non_demo_or_unknown_layout(self):
		for before, after in (
			("[MCX SHOWCASE]", "Customer"),
			("quoted-printable", "base64"),
			("Assignment Update", "Note"),
			("demo.test", "a" * 59),
		):
			raw = self.raw.replace(before, after)
			self.assertEqual(assignment_message(raw, "MCX Helpdesk"), raw)
		self.assertEqual(assignment_message(self.raw, "<script>"), self.raw)
