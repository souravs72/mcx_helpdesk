# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Production-safe idempotent sync — runs on install and every migrate."""

from __future__ import annotations

import frappe

from mcx_helpdesk.setup.dashboard_labels import ensure_dashboard_labels
from mcx_helpdesk.setup.demo import is_demo_mode_enabled, setup_demo_site
from mcx_helpdesk.setup.classification import ensure_classification_setup
from mcx_helpdesk.setup.faq import ensure_faq_setup
from mcx_helpdesk.setup.automation import ensure_automation_setup
from mcx_helpdesk.setup.escalation import ensure_escalation_setup
from mcx_helpdesk.setup.lifecycle import ensure_lifecycle_settings
from mcx_helpdesk.setup.navigation import ensure_helpdesk_shortcuts, ensure_navigation_defaults
from mcx_helpdesk.setup.install import (
	configure_hd_settings,
	ensure_custom_field_metadata,
	ensure_custom_fields,
	ensure_default_sla,
	ensure_issue_types,
	ensure_revoked_status,
	ensure_labels,
	ensure_sub_issue_field_dependency,
	ensure_sub_issue_types,
	ensure_ticket_template_field,
)
from mcx_helpdesk.setup.permissions import ensure_hd_notification_permissions
from mcx_helpdesk.setup.sales_workspace import ensure_sales_note_permissions


def sync_mcx_helpdesk(*, installing=False):
	"""Apply MCX Helpdesk configuration (safe for production; idempotent)."""
	if "helpdesk" not in frappe.get_installed_apps():
		return

	ensure_custom_fields()
	ensure_custom_field_metadata()
	ensure_labels()
	ensure_revoked_status()
	ensure_issue_types()
	ensure_sub_issue_types()
	ensure_ticket_template_field()
	ensure_sub_issue_field_dependency()
	ensure_dashboard_labels()
	ensure_hd_notification_permissions()
	ensure_sales_note_permissions()
	if installing:
		# Demo escalation rules link to departments created by the opt-in seed.
		setup_demo_site()
	ensure_escalation_setup()
	ensure_lifecycle_settings()
	ensure_navigation_defaults()
	ensure_helpdesk_shortcuts()
	ensure_automation_setup()
	ensure_classification_setup()
	if is_demo_mode_enabled():
		ensure_default_sla()
		configure_hd_settings()
		ensure_faq_setup()

	_clear_caches()


def after_install():
	sync_mcx_helpdesk(installing=True)


def after_migrate():
	sync_mcx_helpdesk()


def _clear_caches():
	frappe.clear_cache()
	try:
		from frappe.translate import clear_cache as clear_translation_cache

		clear_translation_cache()
	except Exception:
		pass
