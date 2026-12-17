# MCX service desk demo architecture

Use Frappe 16.61 and Helpdesk 16.3 as the workflow base. The MCX Helpdesk app owns its DocTypes, fixtures, scheduler tasks, permission hooks, and Helpdesk Vue overlays. Standard Frappe CRM and Wiki are candidates for sales and controlled knowledge flows. The installed MCX HRMS and MCX Learning AI apps serve a separate HR/LMS walkthrough. Keep their existing app lifecycle independent.

Model member identity through HD Customer and authenticated contacts. Model operational work with HD Ticket, teams, priorities, business-hours service levels and linked incident/problem/change records. Keep role restrictions on the server across documents, queries, files, reports and RPCs. Run permission-sensitive integration checks as named user roles on an isolated site.

Keep channel adapters at the boundary. Use authenticated, typed POST RPCs where native Frappe ingress is insufficient, stable source IDs for deduplication, and Frappe transaction boundaries for writes. Schedule notifications and external delivery after commit. Extract pure routing, deadlines, retention and chain verification rules and cover all branches.

Use synthetic data and local integrations in the demo. Demonstrate mailbox and CTI delivery through local adapters where providers are unavailable. Treat independent archive immutability, identity federation, recovery targets and regulatory acceptance as deployment work with explicit owners and evidence.
