"""Retain protected snapshots and enforce legal holds through document hooks."""

import hashlib
import json

import frappe
from frappe import _
from frappe.utils import add_days, now_datetime

ARCHIVE_LIMIT = 500


def lock_ticket(ticket):
	if not frappe.db.get_value("HD Ticket", ticket, "name", for_update=True):
		frappe.throw(_("The ticket no longer exists."), frappe.DoesNotExistError)


def guard_activity_edit(doc, method=None):
	previous = doc.get_doc_before_save()
	if not previous:
		return
	fields = ("content", "reference_doctype", "reference_name", "attached_to_doctype", "attached_to_name", "file_url")
	if any(doc.get(field) != previous.get(field) for field in fields):
		guard_deletion(previous)


def guard_deletion(doc, method=None):
	ticket = doc.name if doc.doctype == "HD Ticket" else doc.get("reference_name") or doc.get("attached_to_name")
	if not ticket or (doc.doctype != "HD Ticket" and (doc.get("reference_doctype") or doc.get("attached_to_doctype")) != "HD Ticket"):
		return
	if not frappe.db.exists("HD Ticket", ticket):
		return
	lock_ticket(ticket)
	if frappe.db.exists("MCX Legal Hold", {"ticket": ticket, "active": 1}):
		frappe.throw(_("An active legal hold protects this record from editing or deletion."), frappe.PermissionError)


def archive_ticket(ticket, policy):
	lock_ticket(ticket)
	if frappe.db.exists("MCX Legal Hold", {"ticket": ticket, "active": 1}):
		return
	if frappe.db.exists("MCX Ticket Archive", ticket):
		return
	doc = frappe.get_doc("HD Ticket", ticket, for_update=True)
	if not policy.enabled or doc.ticket_type != policy.ticket_type or doc.status_category != "Resolved":
		return
	cutoff = add_days(now_datetime(), -policy.archive_after_days)
	if not doc.resolution_date or frappe.utils.get_datetime(doc.resolution_date) > cutoff:
		return
	body = {"ticket": doc.as_dict()}
	for kind in ("Communication", "Comment"):
		activity = frappe.get_all(kind, filters={"reference_doctype": "HD Ticket", "reference_name": ticket},
			fields=["name", "content", "creation", "owner"], order_by="creation asc", limit=ARCHIVE_LIMIT + 1)
		if len(activity) > ARCHIVE_LIMIT:
			frappe.throw(_("Ticket activity exceeds the automatic archive limit."))
		body[kind] = activity
	payload = json.dumps(body, sort_keys=True, default=str)
	archive = frappe.get_doc({"doctype": "MCX Ticket Archive", "ticket": ticket, "policy": policy.name,
		"snapshot": payload, "checksum": hashlib.sha256(payload.encode()).hexdigest()})
	archive.flags.mcx_archive_job = True
	archive.insert(ignore_permissions=True)
	return archive.name


def schedule_archives():
	for policy in frappe.get_all("MCX Retention Policy", filters={"enabled": 1}, pluck="name"):
		enqueue_policy(policy)


def process_policy(policy_name):
	policy = frappe.get_doc("MCX Retention Policy", policy_name)
	if not policy.enabled:
		return
	ticket = frappe.qb.DocType("HD Ticket")
	hold = frappe.qb.DocType("MCX Legal Hold")
	archive = frappe.qb.DocType("MCX Ticket Archive")
	candidates = (frappe.qb.from_(ticket).left_join(hold).on((hold.ticket == ticket.name) & (hold.active == 1))
		.left_join(archive).on(archive.ticket == ticket.name).select(ticket.name)
		.where(hold.name.isnull() & archive.name.isnull() & (ticket.ticket_type == policy.ticket_type)
			& (ticket.status_category == "Resolved")
			& (ticket.resolution_date <= add_days(now_datetime(), -policy.archive_after_days)))
		.orderby(ticket.resolution_date).limit(25).run(pluck=True))
	for name in candidates:
		frappe.enqueue(archive_one, ticket=name, policy_name=policy_name, queue="long",
			job_id=f"mcx-archive-ticket-{name}", deduplicate=True)


def archive_one(ticket, policy_name):
	archive_ticket(ticket, frappe.get_doc("MCX Retention Policy", policy_name))


@frappe.whitelist(methods=["POST"])
def queue_policy(policy_name: str) -> dict:
	frappe.only_for("System Manager")
	policy = frappe.get_doc("MCX Retention Policy", policy_name)
	policy.check_permission("write")
	if not policy.enabled:
		frappe.throw(_("Enable and save the policy before queuing archival."))
	enqueue_policy(policy.name)
	return {"queued": True}


def enqueue_policy(policy_name: str):
	frappe.enqueue(process_policy, policy_name=policy_name, queue="long",
		job_id=f"mcx-archive-{policy_name}", deduplicate=True)
