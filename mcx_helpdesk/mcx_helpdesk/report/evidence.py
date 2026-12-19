"""Bounded reports over native records and client-entered evidence."""

import frappe
from frappe import _
from frappe.utils import add_days

from mcx_helpdesk.mcx_helpdesk.report.utils import DETAIL_LIMIT, col, enforce_detail_limit, parse_filters, run_ticket_volume


def _rows(doctype, fields, filters):
	return frappe.get_list(
		doctype, fields=fields, filters=filters, limit_page_length=DETAIL_LIMIT + 1,
		order_by="creation desc",
	)


def _execute(category, filters, native_sources=()):
	frappe.only_for("System Manager")
	frappe.has_permission("MCX Reporting Evidence", "report", throw=True)
	filters = parse_filters(filters)
	date_range = [filters.from_date, filters.to_date]
	evidence_filters = {"category": category, "observed_on": ["between", date_range]}
	if filters.source:
		if not isinstance(filters.source, str):
			frappe.throw(_("Source must be text."), frappe.ValidationError)
		evidence_filters["source"] = filters.source
	fields = ["observed_on", "metric", "source", "reference", "outcome", "retention_class",
		"legal_hold", "sample_count", "success_count", "details"]
	rows = _rows("MCX Reporting Evidence", fields, evidence_filters)
	for row in rows:
		row["origin"] = _("Evidence register")
		if row.sample_count:
			row["rate"] = 100 * row.success_count / row.sample_count
	for doctype, reference, outcome, actor, extra in native_sources:
		if filters.source and filters.source != doctype:
			continue
		if not frappe.has_permission(doctype, "read"):
			continue
		native_filters = {"creation": [">=", filters.from_date], **extra}
		native_filters = [[key, "=", value] if not isinstance(value, list) else [key, *value]
			for key, value in native_filters.items()]
		native_filters.append(["creation", "<", add_days(filters.to_date, 1)])
		for record in _rows(doctype, list(dict.fromkeys(["creation", reference, outcome, actor])), native_filters):
			rows.append(dict(observed_on=record.creation, source=doctype, metric=doctype, origin=_("Frappe"),
				reference=record.get(reference), outcome=record.get(outcome), actor=record.get(actor),
				retention_class=record.get(outcome) if doctype == "MCX Ticket Archive" else None,
				legal_hold=record.get(outcome) if doctype == "MCX Legal Hold" else None))
	enforce_detail_limit(rows, _(category))
	rows.sort(key=lambda row: str(row["observed_on"]), reverse=True)
	columns = [
		col("Observed On", "observed_on", "Datetime", 155), col("Origin", "origin"),
		col("Source or Channel", "source"), col("Event or Metric", "metric"),
		col("Reference", "reference"), col("Actor", "actor"), col("Outcome", "outcome"),
	]
	if category == "Audit and Retention":
		columns.extend([col("Retention Class", "retention_class"), col("Legal Hold", "legal_hold", "Check")])
	if category == "AI Quality":
		# Present the aggregate measures before optional evidence metadata.
		columns = [
			col("Event or Metric", "metric", width=315),
			col("Sample Count", "sample_count", "Int", 120),
			col("Successful Outcomes", "success_count", "Int", 170),
			col("Success Rate", "rate", "Percent", 115),
			col("Notes or Corrective Action", "details", width=325),
			*(column for column in columns if column["fieldname"] != "metric"),
		]
		return columns, rows, _("Summary counts measure usage only. A dash means the measure does not apply.")
	if category == "Incident and Channel":
		columns.append(col("Volume", "sample_count", "Int"))
	columns.append(col("Notes or Corrective Action", "details", width=270))
	return columns, rows, _("Only recorded events and observations are shown. Missing telemetry is unknown.")


def audit(filters=None):
	return _execute("Audit and Retention", filters, (
		("View Log", "reference_name", "reference_doctype", "viewed_by", {"reference_doctype": "HD Ticket"}),
		("Access Log", "report_name", "method", "user", {"reference_document": "HD Ticket"}),
		("Version", "docname", "ref_doctype", "owner", {"ref_doctype": "HD Ticket"}),
		("MCX Ticket Archive", "ticket", "policy", "owner", {}),
		("MCX Legal Hold", "ticket", "active", "owner", {}),
	))


def ai_quality(filters=None):
	columns, rows, message = _execute("AI Quality", filters)
	filters = parse_filters(filters)
	if (not filters.source or filters.source == "MCX AI Outcome") and frappe.has_permission("MCX AI Outcome", "read"):
		from frappe.query_builder.functions import Count, Sum

		event = frappe.qb.DocType("MCX AI Outcome")
		counts = (frappe.qb.get_query("MCX AI Outcome", fields=[event.kind, Count(event.name).as_("total"),
			Sum(event.inserted).as_("inserted")], filters=[
				["creation", ">=", filters.from_date], ["creation", "<", add_days(filters.to_date, 1)],
			], group_by="kind", ignore_permissions=False).run(as_dict=True))
		by_kind = {row.kind: row for row in counts}
		if summaries := by_kind.get("Summary Generated"):
			rows.insert(0, dict(
				origin=_("Frappe"), source="MCX AI Outcome", metric=_("Summaries generated"),
				sample_count=summaries.total, details=_("Generation count only. Accuracy is not rated."),
			))
		for kind, label in (
			("Reply Generated", _("Reply drafts inserted")),
			("Classification Applied", _("Classifications with a recorded correction")),
		):
			if not (row := by_kind.get(kind)):
				continue
			if kind == "Reply Generated":
				success = row.inserted or 0
			else:
				# Cohort matches corrections to tickets classified in the same period.
				applied = frappe.get_list("MCX AI Outcome", filters={
					"kind": kind, "creation": ["between", [filters.from_date, add_days(filters.to_date, 1)]],
				}, pluck="ticket", limit=DETAIL_LIMIT + 1)
				enforce_detail_limit(applied, _("AI classification cohort"))
				success = frappe.db.count("MCX AI Outcome", {"ticket": ["in", applied], "kind": "Classification Corrected",
					"creation": ["<", add_days(filters.to_date, 1)]})
			rows.insert(0, dict(origin=_("Frappe"), source="MCX AI Outcome", metric=label,
				sample_count=row.total, success_count=success, rate=100 * success / row.total))
	return columns, rows, message


def incident(filters=None):
	columns, rows, message = _execute("Incident and Channel", filters, (
		("MCX Problem", "name", "status", "owner", {}),
		("MCX Change Request", "name", "status", "owner", {}),
		("MCX Intake Event", "ticket", "channel", "owner", {}),
	))
	filters = parse_filters(filters)
	if frappe.has_permission("HD Ticket", "read"):
		counts = run_ticket_volume({**filters, "group_by": "Channel"})[1]
		for count in counts:
			if not filters.source or count["bucket"] == filters.source:
				rows.insert(0, dict(origin=_("Frappe"), source=count["bucket"], metric=_("Tickets received"),
					sample_count=count["tickets"], outcome=_("Selected date range")))
	return columns, rows, message


def member_activity(rows, filters):
	"""Return activity only for tickets and records the session user can read."""
	import json

	from frappe.utils import escape_html, strip_html

	tickets = {str(row.ticket): row for row in rows
		if frappe.has_permission("HD Ticket", "read", doc=str(row.ticket))}
	activity = []
	for doctype, reference_type, reference_name, fields in (
		("Communication", "reference_doctype", "reference_name", ["sent_or_received", "content"]),
		("Comment", "reference_doctype", "reference_name", ["comment_type", "content"]),
		("Version", "ref_doctype", "docname", ["data"]),
	):
		if not tickets or not frappe.has_permission(doctype, "read"):
			continue
		records = _rows(doctype, ["name", "creation", "owner", reference_name, *fields], [
			[reference_type, "=", "HD Ticket"], [reference_name, "in", list(tickets)],
			["creation", ">=", filters.from_date], ["creation", "<", add_days(filters.to_date, 1)],
		])
		enforce_detail_limit(records, _(doctype))
		for record in records:
			if not frappe.has_permission(doctype, "read", doc=record.name):
				continue
			kind = record.get("sent_or_received") or record.get("comment_type") or doctype
			content = record.get("content")
			if doctype == "Version":
				try:
					changes = json.loads(record.data or "{}").get("changed", [])
				except ValueError:
					continue
				status = next((change for change in changes if len(change) == 3 and change[0] == "status"), None)
				if not status:
					continue
				kind = _("Status change")
				content = _("{0} → {1}").format(status[1], status[2])
			activity.append(dict(tickets[str(record.get(reference_name))], event_time=record.creation,
				event_type=kind, event_actor=record.owner, event_content=escape_html(strip_html(content or ""))))
	activity.extend(dict(row, event_time=row.creation, event_type=_("Ticket opened")) for row in tickets.values()
		if filters.from_date <= frappe.utils.getdate(row.creation) <= filters.to_date)
	enforce_detail_limit(activity, _("Member 360 History"))
	return sorted(activity, key=lambda row: row["event_time"], reverse=True)
