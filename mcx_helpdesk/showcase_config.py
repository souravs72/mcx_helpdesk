"""Site opt-in for the MCX walkthrough and creation of synthetic cases."""

import frappe


def showcase_enabled() -> bool:
	return frappe.conf.get("mcx_showcase_enabled") is True
