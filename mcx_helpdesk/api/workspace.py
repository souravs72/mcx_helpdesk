# Copyright (c) 2026, Ascra Technologies LLP and contributors
"""Helpdesk navigation. Native Desk still authorizes each operation and document."""

import frappe
from frappe import _

from mcx_helpdesk.api.reports import get_mis_catalogue
from mcx_helpdesk.api.role_hub import INTERNAL_ROLES, get_role_hub


@frappe.whitelist(methods=["GET"])
def get_directory() -> dict:
	roles = set(frappe.get_roles()) & INTERNAL_ROLES
	if frappe.session.user != "Administrator" and (
		not roles or frappe.get_cached_value("User", frappe.session.user, "user_type") != "System User"
	):
		return {"internal": False}

	hub = get_role_hub()
	records = []
	for row in frappe.get_all(
		"DocType",
		filters={"module": "MCX Helpdesk", "istable": 0},
		fields=["name", "issingle"],
		order_by="name",
	):
		if frappe.has_permission(row.name, "read"):
			records.append(
				{
					"name": row.name,
					"label": _(row.name.removeprefix("MCX ")),
					"slug": frappe.scrub(row.name).replace("_", "-"),
					"single": bool(row.issingle),
				}
			)

	# Hub links already enforce configured navigation roles and target permissions.
	links = {item["href"] for section in hub["sections"] for item in section["items"]}
	if hub["walkthrough"] and frappe.get_cached_doc("Page", "mcx-demo-walkthrough").is_permitted():
		links.add(hub["walkthrough"])
	reports = []
	if roles - {"Report Manager"} or frappe.session.user == "Administrator":
		reports = [report for report in get_mis_catalogue() if report["available"]]
	return {
		"internal": True,
		"records": records,
		"reports": reports,
		"links": sorted(links),
		"hub": hub,
	}
