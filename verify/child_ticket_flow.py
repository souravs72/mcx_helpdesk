import sys

import frappe
from mcx_helpdesk.api.child_tickets import create_child, list_children
from mcx_helpdesk.api.ticket import get_one
from mcx_helpdesk.mcx_helpdesk.child_tickets import resolve_parent_if_children_complete
from mcx_helpdesk.setup.demo import setup_demo_site


def expect_error(error_type, call, *args, **kwargs):
	try:
		call(*args, **kwargs)
	except error_type:
		return
	raise AssertionError(f"Expected {error_type.__name__}")


def run(site: str):
	if site != "mcx-sow-smoke.localhost":
		raise SystemExit("Run this test on the isolated MCX site.")
	frappe.init(site=site, sites_path=".")
	frappe.connect()
	frappe.set_user("Administrator")  # nosemgrep: tmp.frappe-semgrep-rules.rules.security.frappe-setuser -- synthetic permission test context
	try:
		frappe.conf.mcx_helpdesk_demo_mode = True
		setup_demo_site()
		frappe.conf.mcx_helpdesk_demo_mode = False

		member = frappe.get_doc(
			doctype="User",
			email="child-member@example.test",
			first_name="Synthetic Member",
			send_welcome_email=0,
			user_type="Website User",
			roles=[{"role": "HD Customer"}],
		).insert()
		agent = frappe.get_doc(
			doctype="User",
			email="child-agent@example.test",
			first_name="Synthetic Agent",
			send_welcome_email=0,
			roles=[{"role": "Agent"}],
		).insert()
		frappe.get_doc(doctype="HD Agent", user=agent.name, agent_name=agent.first_name).insert()
		team = frappe.get_doc("HD Team", "Trading")
		team.append("users", {"user": agent.name})
		team.save()

		parent = frappe.get_doc(
			doctype="HD Ticket",
			subject="Synthetic multi-team settlement incident",
			description="An internal parent ticket for child isolation testing.",
			raised_by=member.name,
			agent_group="Trading",
		).insert()
		frappe.set_user(agent.name)  # nosemgrep: tmp.frappe-semgrep-rules.rules.security.frappe-setuser -- switch to synthetic authorized agent
		child = create_child(
			parent.name,
			"Synthetic back-office settlement trace",
			"Internal investigation.",
			"Logistics",
		)
		other_child = create_child(
			parent.name, "Synthetic risk review", "Internal review.", "Risk"
		)
		child_doc = frappe.get_doc("HD Ticket", child["name"])
		assert child_doc.parent_ticket == parent.name
		assert child_doc.agent_group == "Logistics"
		assert not child_doc.raised_by and not child_doc.customer and not child_doc.contact
		assert {row["name"] for row in list_children(parent.name)} == {
			child["name"],
			other_child["name"],
		}
		expect_error(frappe.ValidationError, create_child, child["name"], "Grandchild")
		expect_error(
			frappe.ValidationError,
			frappe.delete_doc,
			"HD Ticket",
			parent.name,
			ignore_permissions=True,
		)

		parent.reload()
		parent.status = "Closed"
		expect_error(frappe.ValidationError, parent.save)
		assert frappe.db.get_value("HD Ticket", parent.name, "status_category") != "Resolved"

		frappe.set_user(member.name)  # nosemgrep: tmp.frappe-semgrep-rules.rules.security.frappe-setuser -- switch to synthetic member
		expect_error(
			frappe.PermissionError,
			frappe.has_permission,
			"HD Ticket",
			"read",
			child["name"],
			throw=True,
		)
		portal_ticket = get_one(parent.name, is_customer_portal=True)
		assert not portal_ticket.get("children") and not portal_ticket.get("parent_ticket")
		expect_error(frappe.PermissionError, list_children, parent.name)
		expect_error(frappe.PermissionError, create_child, parent.name, "Unauthorized child")

		frappe.set_user(agent.name)  # nosemgrep: tmp.frappe-semgrep-rules.rules.security.frappe-setuser -- restore synthetic agent
		child_doc.status = "Closed"
		child_doc.flags.mcx_status_reason = "Synthetic approved child resolution."
		child_doc.flags.mcx_approved_status_change = True
		child_doc.save()
		frappe.db.set_single_value("MCX Escalation Settings", "auto_resolve_parent_when_children_resolved", 1)
		assert not resolve_parent_if_children_complete(parent.name)
		other_child_doc = frappe.get_doc("HD Ticket", other_child["name"])
		other_child_doc.status = "Closed"
		other_child_doc.flags.mcx_status_reason = "Synthetic approved child resolution."
		other_child_doc.flags.mcx_approved_status_change = True
		other_child_doc.save()
		frappe.db.set_single_value("MCX Escalation Settings", "auto_resolve_parent_when_children_resolved", 0)
		assert not resolve_parent_if_children_complete(parent.name)
		assert frappe.db.get_value("HD Ticket", parent.name, "status_category") != "Resolved"
		frappe.db.set_single_value("MCX Escalation Settings", "auto_resolve_parent_when_children_resolved", 1)
		assert not resolve_parent_if_children_complete(parent.name), "Approval policy must prevent automatic parent closure."
		frappe.db.set_single_value("MCX Lifecycle Settings", "require_close_approval", 0)
		assert resolve_parent_if_children_complete(parent.name)
		assert frappe.db.get_value("HD Ticket", parent.name, "status_category") == "Resolved"
		assert not resolve_parent_if_children_complete(parent.name)
		print(
			"PASS: cross-team child routing, portal isolation, parent close guard "
			"and opt-in native parent resolution"
		)
	finally:
		frappe.db.rollback()
		frappe.destroy()


if __name__ == "__main__":
	run(sys.argv[1])
