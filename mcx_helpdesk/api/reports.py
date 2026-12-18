# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""MIS catalogue for the Helpdesk Reports page (SOW §3.2)."""

from __future__ import annotations

from urllib.parse import quote

import frappe

from mcx_helpdesk.mcx_helpdesk.report.utils import (
	get_catalogue,
	get_helpdesk_catalogue,
	require_catalogue_access,
)


def _with_url(row: dict, section: str) -> dict:
	item = dict(row)
	item["section"] = section
	if item.get("available"):
		report = frappe.get_cached_doc("Report", item["name"]) if frappe.db.exists("Report", item["name"]) else None
		item["available"] = bool(report and not report.disabled and report.is_permitted())
		if item["available"] and not frappe.has_permission(report.ref_doctype, "report"):
			item["available"] = False
	item["url"] = (
		"/app/query-report/" + quote(item["name"]) if item.get("available") else None
	)
	return item


@frappe.whitelist(methods=["GET", "POST"])
def get_mis_catalogue() -> list[dict]:
	"""SOW MIS list plus official Helpdesk reports, with Desk URLs."""
	require_catalogue_access()
	roles = set(frappe.get_roles())
	is_admin = frappe.session.user == "Administrator"
	is_agent = is_admin or bool(roles.intersection({"Agent", "Agent Manager", "System Manager"}))
	is_sales = is_admin or bool(roles.intersection({"Sales User", "Sales Manager", "System Manager"}))
	is_manager = is_admin or bool(roles.intersection({"Sales Manager", "Agent Manager", "System Manager"}))
	out = []
	for row in get_catalogue():
		item = dict(row)
		if item["sow_no"] <= 8:
			item["available"] = item["available"] and is_agent
		elif item["sow_no"] == 9:
			item["available"] = item["available"] and is_sales
		elif item["sow_no"] == 10:
			item["available"] = item["available"] and is_manager
		elif item["sow_no"] == 11:
			item["available"] = item["available"] and bool(
				roles.intersection({"Sales User", "Sales Manager", "Agent", "Agent Manager", "System Manager"})
			)
		if item["sow_no"] >= 12:
			item["available"] = item["available"] and (is_admin or "System Manager" in roles)
		out.append(_with_url(item, "mis"))
	if is_agent:
		out.extend(_with_url(row, "helpdesk") for row in get_helpdesk_catalogue())
	return out
