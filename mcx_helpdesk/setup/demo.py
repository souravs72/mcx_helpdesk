# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Seed sample users and teams when demo mode is explicitly enabled."""

from __future__ import annotations

import frappe
from frappe import _

from mcx_helpdesk.constants import DEMO_AGENTS, TEAMS
from mcx_helpdesk.setup.classification import ensure_classification_setup
from mcx_helpdesk.setup.install import ensure_agent, ensure_team, ensure_user


def is_demo_mode_enabled() -> bool:
	"""Only the JSON boolean true enables automatic demo seeding."""
	return frappe.local.conf.get("mcx_helpdesk_demo_mode") is True


def require_demo_mode():
	if "helpdesk" not in frappe.get_installed_apps():
		frappe.throw(_("Helpdesk app is not installed on this site"))
	if not is_demo_mode_enabled():
		frappe.throw(_("Enable MCX Helpdesk demo mode on a disposable site before seeding samples."))


def setup_demo_site():
	"""Seed demo users and departments on a site opted into demo mode."""
	if not is_demo_mode_enabled():
		return

	setup_demo_agents_and_teams()
	from mcx_helpdesk.setup.lifecycle import ensure_lifecycle_settings

	ensure_lifecycle_settings()


def setup_demo_agents_and_teams():
	team_users: dict[str, list[str]] = {team: [] for team in TEAMS}

	for agent in DEMO_AGENTS:
		ensure_user(agent["email"], agent["full_name"])
		ensure_agent(agent["email"], agent["full_name"])
		team = agent["team"]
		if team in team_users:
			team_users[team].append(agent["email"])

	for team in TEAMS:
		users = team_users.get(team, [])
		if users:
			ensure_team(team, users)
		elif frappe.db.exists("HD Team", team):
			frappe.db.set_value("HD Team", team, "disabled", 1)
	ensure_classification_setup()
