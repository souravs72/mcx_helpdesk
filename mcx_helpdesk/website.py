"""Presentation assets for the installed Helpdesk Studio member app."""

import frappe


def update_context(context: frappe._dict) -> None:
	"""Decorate the compiled member portal through Frappe's website context."""
	if (
		context.template == "templates/generators/app_renderer.html"
		and context.frappe_app == "helpdesk"
		and context.app_name == "helpdesk"
	):
		stylesheet = "/assets/mcx_helpdesk/css/member-portal.css"
		context.stylesheets = [*(context.stylesheets or []), stylesheet]
