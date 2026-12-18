import sys

import frappe
from frappe.desk.form.assign_to import add as assign_to
from helpdesk.consts import DEFAULT_SLA

from mcx_helpdesk.mcx_helpdesk.lifecycle_approval import (
	approval_query_conditions,
	decide_ticket_action,
	request_ticket_action,
)
from mcx_helpdesk.setup.demo import setup_demo_site


def expect_error(error_type, call, *args, **kwargs):
	try:
		call(*args, **kwargs)
	except error_type:
		return
	raise AssertionError(f"Expected {error_type.__name__}")


def make_user(email, first_name, role):
	return frappe.get_doc(
		doctype="User",
		email=email,
		first_name=first_name,
		send_welcome_email=0,
		roles=[{"role": role}],
	).insert()


def make_agent(email, first_name, roles):
	user = frappe.get_doc(
		doctype="User",
		email=email,
		first_name=first_name,
		send_welcome_email=0,
		roles=[{"role": role} for role in roles],
	).insert()
	frappe.get_doc(doctype="HD Agent", user=user.name, agent_name=first_name).insert()
	team = frappe.get_doc("HD Team", "Trading")
	team.append("users", {"user": user.name})
	team.save()
	return user


def make_ticket(member, subject):
	return frappe.get_doc(
		doctype="HD Ticket",
		subject=subject,
		description="Synthetic approval lifecycle scenario.",
		raised_by=member.name,
		agent_group="Trading",
		sla=DEFAULT_SLA,
	).insert()


def run(site: str):
	if site != "mcx-sow-smoke.localhost":
		raise SystemExit("Run this test on the isolated MCX site.")
	frappe.init(site=site, sites_path=".")
	frappe.connect()
	frappe.set_user("Administrator")
	try:
		frappe.conf.mcx_helpdesk_demo_mode = True
		setup_demo_site()
		frappe.conf.mcx_helpdesk_demo_mode = False
		settings = frappe.get_single("MCX Lifecycle Settings")
		assert settings.require_close_approval
		assert settings.require_revoke_approval
		assert settings.require_reassignment_approval

		member = frappe.get_doc(
			doctype="User",
			email="approval-member@example.test",
			first_name="Approval Member",
			send_welcome_email=0,
			user_type="Website User",
			roles=[{"role": "HD Customer"}],
		).insert()
		agent = make_agent("approval-agent@example.test", "Approval Agent", ["Agent"])
		unauthorized = make_agent("approval-other-agent@example.test", "Other Agent", ["Agent"])
		manager = make_agent(
			"approval-manager@example.test", "Approval Manager", ["Agent", "Agent Manager"]
		)
		target = make_agent("approval-target@example.test", "Target Agent", ["Agent"])
		close_status = frappe.db.get_value(
			"HD Ticket Status", {"category": "Resolved", "name": ["!=", "Revoked"]}, "name"
		)
		assert close_status, "The site must provide a Resolved ticket status."

		close_ticket = make_ticket(member, "Synthetic close approval")
		# Seed the native initial assignee before exercising approval enforcement.
		settings.require_reassignment_approval = 0
		settings.save(ignore_permissions=True)
		assign_to({"assign_to": [agent.name], "doctype": "HD Ticket", "name": close_ticket.name})
		settings.require_reassignment_approval = 1
		settings.save(ignore_permissions=True)
		frappe.set_user(agent.name)
		close_request = request_ticket_action(
			close_ticket.name,
			"close",
			"Member confirmed the issue is resolved.",
		target_status=close_status,
		)
		assert close_request["status"] == "Pending" and close_request["created"]
		assert frappe.db.get_value("HD Ticket", close_ticket.name, "status") == close_ticket.status
		assert approval_query_conditions(agent.name) == (
			f"`tabMCX Ticket Approval`.`requested_by` = {frappe.db.escape(agent.name)}"
		)
		replay = request_ticket_action(
			close_ticket.name,
			"close",
			"Member confirmed the issue is resolved.",
			target_status=close_status,
		)
		assert replay == {"approval": close_request["approval"], "status": "Pending", "created": False}

		direct = frappe.get_doc("HD Ticket", close_ticket.name)
		direct.status = close_status
		direct.mcx_status_reason = "Reason supplied, approval intentionally omitted."
		expect_error(frappe.ValidationError, direct.save)
		assert frappe.db.get_value("HD Ticket", close_ticket.name, "status") == close_ticket.status

		expect_error(
			frappe.PermissionError,
			assign_to,
			{"assign_to": [target.name], "doctype": "HD Ticket", "name": close_ticket.name},
		)
		frappe.set_user(unauthorized.name)
		expect_error(frappe.PermissionError, decide_ticket_action, close_request["approval"], "Approved")
		frappe.set_user(manager.name)
		assert approval_query_conditions(manager.name) is None
		assert decide_ticket_action(close_request["approval"], "Rejected", "More evidence is required.")["status"] == "Rejected"
		assert frappe.db.get_value("HD Ticket", close_ticket.name, "status") == close_ticket.status

		approved_ticket = make_ticket(member, "Synthetic approved close")
		frappe.set_user(agent.name)
		approved_request = request_ticket_action(
			approved_ticket.name,
			"close",
			"The verified issue is resolved.",
			target_status=close_status,
		)
		frappe.set_user(manager.name)
		assert decide_ticket_action(approved_request["approval"], "Approved")["status"] == "Approved"
		assert frappe.db.get_value("HD Ticket", approved_ticket.name, "status") == close_status
		assert frappe.db.exists(
			"Comment",
			{
				"reference_doctype": "HD Ticket",
				"reference_name": approved_ticket.name,
				"comment_type": "Info",
				"content": ["like", "Close:%"],
			},
		)

		frappe.set_user(agent.name)
		revoke_request = request_ticket_action(
			approved_ticket.name,
			"revoke",
			"Duplicate request was withdrawn by the authorized member.",
			target_status="Revoked",
		)
		frappe.set_user(manager.name)
		assert decide_ticket_action(revoke_request["approval"], "Approved")["status"] == "Approved"
		assert frappe.db.get_value("HD Ticket", approved_ticket.name, "status") == "Revoked"

		reassign_ticket_doc = make_ticket(member, "Synthetic reassignment approval")
		frappe.set_user(agent.name)
		reassign_request = request_ticket_action(
			reassign_ticket_doc.name,
			"reassign",
			"Route to the specialist team for follow-up.",
			target_user=target.name,
		)
		frappe.set_user(manager.name)
		assert decide_ticket_action(reassign_request["approval"], "Approved")["status"] == "Approved"
		assert frappe.db.exists(
			"ToDo",
			{
				"reference_type": "HD Ticket",
				"reference_name": reassign_ticket_doc.name,
				"allocated_to": target.name,
			},
		)

		stale_ticket = make_ticket(member, "Synthetic stale approval")
		frappe.set_user(agent.name)
		stale_request = request_ticket_action(
			stale_ticket.name,
			"close",
			"Issue appeared resolved when requested.",
			target_status=close_status,
		)
		other_open_status = frappe.db.get_value(
			"HD Ticket Status", {"name": ["!=", stale_ticket.status]}, "name"
		)
		assert other_open_status
		frappe.db.set_value("HD Ticket", stale_ticket.name, "status", other_open_status)
		frappe.set_user(manager.name)
		assert decide_ticket_action(stale_request["approval"], "Approved")["status"] == "Stale"
		assert frappe.db.get_value("HD Ticket", stale_ticket.name, "status") == other_open_status

		self_approval_ticket = make_ticket(member, "Synthetic self approval")
		frappe.set_user(manager.name)
		self_request = request_ticket_action(
			self_approval_ticket.name,
			"close",
			"Requester and approver must be different.",
			target_status=close_status,
		)
		expect_error(frappe.PermissionError, decide_ticket_action, self_request["approval"], "Approved")
		print("PASS: approval policy seeding, immutable request queue, bypass denial, rejection, close/revoke/reassign decisions, self-approval and stale-state guards")
	finally:
		frappe.db.rollback()
		frappe.destroy()


if __name__ == "__main__":
	run(sys.argv[1])
