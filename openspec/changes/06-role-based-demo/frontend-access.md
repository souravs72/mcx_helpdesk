# Phase 6 — Role-based demo frontend

## Requirement

Every MCX demo workflow must be discoverable from a role-appropriate frontend entry point. Navigation must describe the activity a role can perform while preserving Frappe server-side permissions at the destination.

## Design

- `MCX Operations` is a role-filtered Desk Workspace for internal users.
- `MCX Role Hub` is the role-aware launch page. Its GET API reads the client-editable `MCX Navigation Item` records and returns only enabled links visible to the current role.
- Native Helpdesk Vue routes remain the source for ticket queues, customer portal, knowledge base and standard dashboards. The supported MCX sidebar override adds internal links to the role hub and MIS catalogue without changing Helpdesk source files.
- `MCX Sales Workspace` and `MCX MIS Catalogue` remain requirement-specific pages linked from the role hub.
- `HD Customer` and `HD Customer Manager` use the Helpdesk portal and are not granted internal Desk pages.

## Acceptance checklist

- [x] Agent sees ticket queue, knowledge base, scoped MIS, Problem and Change entry points.
- [x] Agent Manager sees queue management, lifecycle approvals, SLA/escalation controls and manager reports.
- [x] Sales User sees mapped-member workspace, CRM leads and owner-scoped reporting.
- [x] Sales Manager sees sales workspace, aggregate team agenda outcomes and manager reports.
- [x] Report Manager sees native Report Builder and Auto Email Report entry points without receiving ticket or sales access by implication.
- [x] System Manager sees all internal sections plus Report Builder, scheduled reports, AI settings and Helpdesk home.
- [x] Customer portal roles remain outside internal Desk pages.
- [x] Acceptance exercises the role hub for Agent, Sales User, Sales Manager and System Manager.
- [x] Destination routes remain protected by their own DocType/API permissions.
- [x] Loading, empty and error states are present on the custom role hub.
- [x] User-visible strings are translatable and dynamic values are escaped before DOM insertion.
- [x] Navigation defaults are idempotently seeded and client-editable through a standard DocType.
- [x] Navigation targets are allowlisted internal target types and preserve destination permissions.

## Evidence

- `verify/run-smoke.sh /home/ascra/Projects/frappe-bench sales` passes on an isolated site.
- Page and Workspace metadata sync successfully through install and repeated migrate.
- Ruff, JavaScript syntax, Python AST, JSON validation and Frappe Semgrep pass for the role hub/API changes.

## Reconciliation and activation gate

- Preserve the installed Helpdesk native shell and updated relative-import build resolver.
- Serve Reports and Operations within Helpdesk, with Frappe Desk links for permitted workflows.
- Retain candidate server-side lifecycle approval and sales ownership checks.
- Preserve client navigation edits, disabled state and deletion through repeated sync.
- Verify both fresh optional-CRM installation and an upgrade of mcx.site with a backup.
- Exercise temporary role-isolated accounts through actual browser pages and direct RPC.
- Record unsupported SOW reports as unavailable, never as working navigation.
