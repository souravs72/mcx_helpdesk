# MCX site reconciliation

The active checkout was saved as `50e11cb` before merging the SOW implementation.
The reconciliation retains the active frontend's compatibility with Helpdesk 16.3.0:
its native application shell, nested router and build-time resolution of relative imports.
Older copied Sidebar and layout overrides are removed. No Helpdesk source edits are required.

Reports and Operations are native Helpdesk routes. Operations reads client-managed
MCX Navigation Item documents; internal sales and reporting roles use the standard
Desk MCX Operations Workspace and Role Hub. Portal users remain on the native customer portal.

The SOW branch supplies permission-scoped reports, sales workspace, agendas, approvals,
ITIL records, and intake. Ticket closure, revocation and reassignment use the approval
service. Three additional reports use the MCX Reporting Evidence register together with
recorded Frappe audit and operational data where available. AI outcomes, retention observations
and external channel failures require evidence from the client process or integration.
Member 360 shows saved activity visible to the current role.

Navigation labels and destinations can be edited without changing document identity.
A versioned seed marker preserves disabled and deleted entries on later migrations.
Navigation does not grant permission to its destinations. Source and database backups
are retained before activation.

Verification commands:

- `bash verify/run-smoke.sh /home/ascra/Projects/frappe-bench sales`
- `bash verify/run-smoke.sh /home/ascra/Projects/frappe-bench lifecycle`
- `MCX_HELPDESK_DESK=/home/ascra/Projects/frappe-bench/apps/helpdesk/desk node desk/build.mjs`
- From bench/sites: `../env/bin/python ../apps/mcx_helpdesk/verify/live_role_access.py mcx.site http://127.0.0.1:8001 /tmp/mcx-live-evidence`

The live verification creates temporary role-isolated accounts and removes them afterward.
It does not modify existing tickets or client configuration. Browser evidence and role
results are written outside the repository.
