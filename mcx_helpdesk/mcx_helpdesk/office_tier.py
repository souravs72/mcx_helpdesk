# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Validate HD Ticket office tier (Front / Middle / Back Office)."""

from __future__ import annotations

import frappe
from frappe import _

from mcx_helpdesk.constants import OFFICE_TIERS


def validate_office_tier(doc, method=None):
	"""Empty is allowed. Any set value must be one of OFFICE_TIERS."""
	if doc.doctype != "HD Ticket":
		return
	if not _has_office_tier_column():
		return
	value = doc.get("mcx_office_tier") or ""
	if not value:
		return
	if not isinstance(value, str) or value not in OFFICE_TIERS:
		frappe.throw(
			_("Office must be Front Office, Middle Office, or Back Office."),
			frappe.ValidationError,
		)


def _has_office_tier_column() -> bool:
	return bool(frappe.db.has_column("HD Ticket", "mcx_office_tier"))
