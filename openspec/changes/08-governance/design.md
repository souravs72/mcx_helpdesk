# Operational telemetry and records governance

Capture AI classification application and corrections, and reply generation and draft insertion.
Never store prompt or reply content as telemetry. Keep HTTP failure events independent of the
failed request transaction and store only channel and status. Integrations can submit sanitized
failure codes when failures occur before a request reaches Frappe.

A retention policy selects a ticket type and the age after resolution. Archive eligible
records as protected snapshots without deleting originals. Active legal holds block archive
creation and deletion of ticket and conversation records. Compliance actions require System
Manager permissions. Deploy without enabled retention policies.
