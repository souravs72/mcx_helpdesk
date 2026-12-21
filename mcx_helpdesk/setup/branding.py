"""Explicit, site-scoped branding setup. Run as System Manager through Bench."""

import frappe


def apply_branding(name: str = "MCX Helpdesk", logo: str = "/assets/mcx_helpdesk/mcx-mark.svg"):
	frappe.only_for("System Manager")
	settings = {
		"Website Settings": {
			"app_name": name, "app_logo": logo, "favicon": logo, "splash_image": logo,
			"footer_powered": frappe.utils.escape_html(name),
		},
		"System Settings": {
			"app_name": name, "disable_standard_email_footer": 1, "hide_footer_in_auto_email_reports": 1,
		},
		"Navbar Settings": {"app_logo": logo},
		"HD Settings": {"brand_name": name, "brand_logo": logo, "favicon": logo},
	}
	if "crm" in frappe.get_installed_apps():
		settings["FCRM Settings"] = {"brand_name": "CRM", "brand_logo": logo, "favicon": logo}

	for doctype, values in settings.items():
		doc = frappe.get_single(doctype)
		for field, value in values.items():
			if not doc.get(field) or doc.get(field) in ("Frappe", "ERPNext"):
				doc.set(field, value)
		if doctype == "Navbar Settings":
			for item in doc.help_dropdown:
				if item.is_standard and item.item_label in ("About", "Frappe Support"):
					item.hidden = 1
		doc.save()

	for field, old, new in (
		("description", "Create no-code reports using Frappe's native builder.", "Create reports without writing code."),
		("activity", "Manage the configured service process using standard Frappe forms.", "Review and update service settings."),
	):
		for item in frappe.get_all("MCX Navigation Item", filters={field: old}, pluck="name"):
			doc = frappe.get_doc("MCX Navigation Item", item)
			if doc.get(field) == old:
				doc.set(field, new)
				doc.save()


def brand_desk(bootinfo: dict) -> None:
	"""Use the site mark for the administration launcher without changing access or routing."""
	if not frappe.conf.get("mcx_brand_desk"):
		return
	bootinfo["mcx_brand_desk"] = True
	logo = frappe.get_website_settings("app_logo")
	for app in bootinfo.get("app_data", []):
		if app.get("app_name") == "frappe":
			app["app_title"] = frappe._("Administration")
			if logo:
				app["app_logo_url"] = logo
