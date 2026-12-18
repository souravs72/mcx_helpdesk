# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

OUTCOMES = {"Pending", "Done", "Deferred", "Follow-up Required"}


class MCXDailyAgenda(Document):
    def validate(self):
        if self.is_new() and self.sales_owner != frappe.session.user:
            frappe.throw(_("You can create an agenda only for your own account."), frappe.PermissionError)
        if self.agenda_key != f"{self.sales_owner}-{self.agenda_date}":
            frappe.throw(_("Agenda key must match its owner and date."), frappe.ValidationError)
        previous = self.get_doc_before_save()
        if previous and (
            previous.sales_owner != self.sales_owner or previous.agenda_date != self.agenda_date
        ):
            frappe.throw(_("Agenda owner and date cannot be changed."), frappe.PermissionError)

        old_items = {
            (row.source_doctype, row.source_name): row for row in (previous.items if previous else [])
        }
        seen = set()
        for row in self.items:
            key = (row.source_doctype, row.source_name)
            if key in seen:
                frappe.throw(_("An agenda source can appear only once."), frappe.ValidationError)
            seen.add(key)
            if previous and not self.flags.get("mcx_agenda_refresh") and key not in old_items:
                frappe.throw(_("Refresh the agenda to add or remove source items."), frappe.PermissionError)
            if row.outcome not in OUTCOMES:
                frappe.throw(_("Choose a valid end-of-day outcome."), frappe.ValidationError)
            if len((row.outcome_note or "").strip()) > 1000:
                frappe.throw(_("Outcome notes must be at most 1000 characters."), frappe.ValidationError)
            if not previous and (row.outcome != "Pending" or row.outcome_by or row.outcome_at):
                frappe.throw(_("New agenda items must start as Pending."), frappe.ValidationError)
            if previous and key not in old_items and not self.flags.get("mcx_agenda_refresh"):
                continue
            if previous and key in old_items:
                old = old_items[key]
                for field in ("title", "due_at", "priority", "source_doctype", "source_name", "is_active"):
                    if row.get(field) != old.get(field) and not self.flags.get("mcx_agenda_refresh"):
                        frappe.throw(
                            _("Agenda source details can only change during refresh."), frappe.PermissionError
                        )
                if row.has_value_changed("outcome"):
                    row.outcome_by = frappe.session.user
                    row.outcome_at = now_datetime()
                elif not self.flags.get("mcx_agenda_refresh"):
                    row.outcome_by = old.outcome_by
                    row.outcome_at = old.outcome_at
                    if row.outcome_note != old.outcome_note and not row.has_value_changed("outcome"):
                        row.outcome_by = frappe.session.user
                        row.outcome_at = now_datetime()
                else:
                    row.outcome = old.outcome
                    row.outcome_note = old.outcome_note
                    row.outcome_by = old.outcome_by
                    row.outcome_at = old.outcome_at
