# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""MIS catalogue for the Helpdesk Reports page (SOW §3.2)."""

from __future__ import annotations

from urllib.parse import quote

import frappe

from mcx_helpdesk.mcx_helpdesk.report.utils import (
	get_catalogue,
	get_helpdesk_catalogue,
	require_report_access,
)


def _with_url(row: dict, section: str) -> dict:
	item = dict(row)
	item["section"] = section
	item["url"] = (
		"/app/query-report/" + quote(item["name"]) if item.get("available") else None
	)
	return item


@frappe.whitelist(methods=["GET", "POST"])
def get_mis_catalogue() -> list[dict]:
	"""SOW MIS list plus official Helpdesk reports, with Desk URLs."""
	require_report_access()
	out = [_with_url(row, "mis") for row in get_catalogue()]
	out.extend(_with_url(row, "helpdesk") for row in get_helpdesk_catalogue())
	return out
