import sys

import frappe
from helpdesk.consts import DEFAULT_SLA

from mcx_helpdesk.mcx_helpdesk.itil import (
	complete_change_request,
	decide_change_request,
	get_problem_sla_evidence,
	request_change_approval,
)


def expect_error(error_type, call, *args, **kwargs):
	try:
		call(*args, **kwargs)
	except error_type:
		return
	raise AssertionError(f"Expected {error_type.__name__}")


def make_agent(email, name, roles):
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": name,
			"send_welcome_email": 0,
			"roles": [{"role": role} for role in roles],
		}
	).insert()
	frappe.get_doc({"doctype": "HD Agent", "user": user.name, "agent_name": name}).insert()
	team = frappe.get_doc("HD Team", "Trading") if frappe.db.exists("HD Team", "Trading") else frappe.get_doc(
		{"doctype": "HD Team", "team_name": "Trading"}
	)
	if not any(row.user == user.name for row in team.users):
		team.append("users", {"user": user.name})
	team.save(ignore_permissions=True)
	return user


def make_ticket(member, subject, record_type="Incident"):
	return frappe.get_doc(
		{
			"doctype": "HD Ticket",
			"subject": subject,
			"description": "Synthetic ITIL workflow test.",
			"raised_by": member.name,
			"agent_group": "Trading",
			"sla": DEFAULT_SLA,
			"mcx_work_record_type": record_type,
		}
	).insert()


def run(site):
	if site != "mcx-sow-smoke.localhost":
		raise SystemExit("Run this test on the isolated MCX site.")
	frappe.init(site=site, sites_path=".")
	frappe.connect()
	frappe.set_user("Administrator")
	try:
		member = frappe.get_doc(
			{
				"doctype": "User",
				"email": "itil-member@example.test",
				"first_name": "ITIL Member",
				"send_welcome_email": 0,
				"user_type": "Website User",
				"roles": [{"role": "HD Customer"}],
			}
		).insert()
		agent = make_agent("itil-agent@example.test", "ITIL Agent", ["Agent"])
		manager = make_agent("itil-manager@example.test", "ITIL Manager", ["Agent", "Agent Manager"])

		incident = make_ticket(member, "Synthetic trading gateway interruption")
		service_request = make_ticket(member, "Synthetic market data access request", "Service Request")
		assert incident.mcx_work_record_type == "Incident"
		assert service_request.mcx_work_record_type == "Service Request"
		assert incident.ticket_type == service_request.ticket_type
		assert incident.sla == service_request.sla == DEFAULT_SLA

		problem = frappe.get_doc(
			{
				"doctype": "MCX Problem",
				"title": "Synthetic trading gateway root cause",
				"description": "Two order sessions dropped during the same gateway incident.",
				"linked_incidents": [{"incident": incident.name}],
			}
		).insert()
		assert problem.linked_incidents[0].sla == DEFAULT_SLA
		assert problem.linked_incidents[0].sla_status
		evidence = get_problem_sla_evidence(problem.name)
		assert evidence[0]["ticket"] == incident.name and evidence[0]["sla"] == DEFAULT_SLA
		expect_error(
			frappe.ValidationError,
			lambda: frappe.get_doc(
				{
					"doctype": "MCX Problem",
					"title": "Synthetic invalid problem",
					"description": "Duplicate links are invalid.",
					"linked_incidents": [{"incident": incident.name}, {"incident": incident.name}],
				}
			).insert(),
		)

		change = frappe.get_doc(
			{
				"doctype": "MCX Change Request",
				"title": "Synthetic gateway failover change",
				"change_type": "Normal",
				"risk": "Medium",
				"description": "Move a synthetic trading gateway to its standby path.",
				"implementation_plan": "Switch the demo gateway route and verify order acknowledgements.",
				"rollback_plan": "Restore the previous route and verify acknowledgements.",
				"affected_problem": problem.name,
				"affected_tickets": [
					{"ticket": incident.name, "impact_note": "Order entry interrupted."},
					{"ticket": service_request.name, "impact_note": "Member checks fallback access."},
				],
			}
		).insert()
		direct = frappe.get_doc("MCX Change Request", change.name)
		direct.status = "Approved"
		expect_error(frappe.PermissionError, direct.save)

		frappe.set_user(agent.name)
		request = request_change_approval(change.name, "Risk review and failover window are documented.")
		assert request["status"] == "Pending Approval"
		expect_error(
			frappe.PermissionError,
			decide_change_request,
			change.name,
			"Approved",
			"Requester cannot approve.",
		)
		frappe.set_user(manager.name)
		decision = decide_change_request(change.name, "Approved", "Risk and rollback plan reviewed.")
		assert decision["status"] == "Approved"
		completed = complete_change_request(change.name, "Standby path passed synthetic order acknowledgement checks.")
		assert completed["status"] == "Implemented"
		assert frappe.db.get_value("MCX Change Request", change.name, "decided_by") == manager.name

		frappe.set_user("Administrator")
		frappe.conf.mcx_helpdesk_demo_mode = True
		from mcx_helpdesk.setup.seed_data import seed_mcx_demo_data

		seed_mcx_demo_data()
		seed_mcx_demo_data()
		assert frappe.db.count("MCX Problem", {"title": "MCX trading gateway reliability"}) == 1
		assert frappe.db.count("MCX Change Request", {"title": "MCX trading gateway standby failover"}) == 1
		assert frappe.db.get_value(
			"MCX Change Request", {"title": "MCX trading gateway standby failover"}, "status"
		) == "Approved"
		print("PASS: incident/request distinction, problem links, native SLA evidence, change approval and implementation audit")
	finally:
		frappe.destroy()


if __name__ == "__main__":
	run(sys.argv[1])
