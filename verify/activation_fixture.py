import sys

import frappe

from mcx_helpdesk.setup.demo_sla_tickets import setup_demo_sla_tickets
from mcx_helpdesk.setup.faq import DEFAULT_FAQS, FAQ_CATEGORY_PREFIX
from mcx_helpdesk.setup.seed_data import seed_mcx_demo_data

site, action = sys.argv[1:]
if site != "mcx-sow-smoke.localhost" or action not in {"seed", "check"}:
	raise SystemExit("Use mcx-sow-smoke.localhost and either seed or check.")
frappe.init(site=site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")

ticket_filters = {"subject": "A demo ticket"}
mailbox = "MCX independent mailbox"
category_label = next(iter(DEFAULT_FAQS))
article_title = DEFAULT_FAQS[category_label][0]["title"]
article_content = "<p>Private draft maintained by the site administrator.</p>"
if action == "seed":
	ticket = frappe.get_doc(
		doctype="HD Ticket",
		subject=ticket_filters["subject"],
		description="Synthetic record carrying an ordinary legacy subject.",
		raised_by="mcx-smoke-member@example.invalid",
	)
	ticket.insert()
	account = frappe.get_doc(
		doctype="Email Account",
		email_account_name=mailbox,
		email_id="mcx-smoke-mailbox@example.invalid",
	)
	account.db_insert()
	account.db_set({"enable_incoming": 1, "append_to": "Issue"})
	frappe.db.set_single_value("HD Settings", "default_priority", "Low")
	category = frappe.get_doc(
		doctype="HD Article Category", category_name=f"{FAQ_CATEGORY_PREFIX} — {category_label}"
	).insert()
	frappe.get_doc(
		doctype="HD Article", title=article_title, content=article_content,
		category=category.name, status="Draft", author="Administrator",
	).insert()
	frappe.db.commit()
	print("Seeded legacy-subject ticket and unrelated incoming mailbox")
else:
	for seed in (seed_mcx_demo_data, setup_demo_sla_tickets):
		try:
			seed()
		except frappe.ValidationError as error:
			assert "Enable MCX Helpdesk demo mode" in str(error), error
		else:
			raise AssertionError(f"{seed.__name__} must require demo opt-in")
	assert "mcx_helpdesk" in frappe.get_installed_apps()
	assert frappe.db.count("HD Ticket", ticket_filters) == 1
	assert frappe.db.get_value("Email Account", mailbox, "append_to") == "Issue"
	assert not frappe.db.exists("User", "mcx.trading.agent@example.invalid")
	assert frappe.db.get_single_value("HD Settings", "default_priority") == "Low"
	article = frappe.db.get_value("HD Article", {"title": article_title}, ["content", "status"])
	assert article == (article_content, "Draft"), article
	assert frappe.get_meta("HD Ticket").has_field("sub_issue_type")
	print("PASS: MCX metadata installed, existing ticket, mailbox, Helpdesk settings and FAQ draft preserved, no default demo agent")
frappe.destroy()
