# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Safe setup for configurable ticket lifecycle approvals."""

from __future__ import annotations

import frappe

from mcx_helpdesk.setup.demo import is_demo_mode_enabled


def ensure_lifecycle_settings():
	"""Create lifecycle policy with non-invasive defaults; opt demo sites into approvals once."""
	if not frappe.db.exists("DocType", "MCX Lifecycle Settings"):
		return
	if frappe.db.exists("MCX Lifecycle Settings", "MCX Lifecycle Settings"):
		if is_demo_mode_enabled():
			settings = frappe.get_single("MCX Lifecycle Settings")
			if not settings.demo_defaults_seeded:
				settings.require_close_approval = 1
				settings.require_revoke_approval = 1
				settings.require_reassignment_approval = 1
				settings.demo_defaults_seeded = 1
				settings.save(ignore_permissions=True)
		return

	demo_mode = is_demo_mode_enabled()
	frappe.get_doc(
		{
			"doctype": "MCX Lifecycle Settings",
			"require_close_approval": int(demo_mode),
			"require_revoke_approval": int(demo_mode),
			"require_reassignment_approval": int(demo_mode),
			"approver_role": "Agent Manager",
			"demo_defaults_seeded": int(demo_mode),
		}
	).insert(ignore_permissions=True)
