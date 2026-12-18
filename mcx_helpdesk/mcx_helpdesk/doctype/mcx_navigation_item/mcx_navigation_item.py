# Copyright (c) 2026, Ascra Technologies LLP and contributors

from __future__ import annotations

import re

import frappe
from frappe import _
from frappe.model.document import Document

TARGET_TYPES = {"Desk Page", "Helpdesk Route", "Query Report", "DocType List"}


class MCXNavigationItem(Document):
	def validate(self):
		if self.target_type not in TARGET_TYPES:
			frappe.throw(_("Choose a supported navigation target type."), frappe.ValidationError)
		target = (self.target or "").strip()
		if not target or target.startswith(("/", "http:", "https:", "javascript:", "#")):
			frappe.throw(_("Navigation targets must be internal names, not URLs."), frappe.ValidationError)
		if self.target_type == "Helpdesk Route":
			from mcx_helpdesk.api.role_hub import _href
			if not _href(self.target_type, target):
				frappe.throw(_("Choose a supported Helpdesk route."), frappe.ValidationError)
		if self.target_type == "Desk Page":
			if not re.fullmatch(r"[a-z0-9-]+", target) or not frappe.db.exists("Page", target):
				frappe.throw(_("Choose an existing Desk Page name."), frappe.ValidationError)
		if self.target_type == "Query Report" and not frappe.db.exists("Report", target):
			frappe.throw(_("Query Report {0} does not exist.").format(target), frappe.ValidationError)
		if self.target_type == "DocType List" and not frappe.db.exists("DocType", target):
			frappe.throw(_("DocType {0} does not exist.").format(target), frappe.ValidationError)
		if not self.roles:
			frappe.throw(_("Select at least one visible role."), frappe.ValidationError)
		self.target = target
		self.sequence = max(0, int(self.sequence or 0))
