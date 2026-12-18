# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from mcx_helpdesk.mcx_helpdesk.report.utils import run_top_issues


def execute(filters=None):
	return run_top_issues(filters)
