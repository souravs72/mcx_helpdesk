# Copyright (c) 2026, Ascra Technologies LLP and contributors

from mcx_helpdesk.setup.demo import is_demo_mode_enabled

from mcx_helpdesk.setup.faq import ensure_faq_setup


def execute():
	if is_demo_mode_enabled():
		ensure_faq_setup()
