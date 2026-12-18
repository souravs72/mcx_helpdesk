# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from mcx_helpdesk.mcx_helpdesk.report.utils import run_ageing_and_backlog


def execute(filters=None):
	return run_ageing_and_backlog(filters)
