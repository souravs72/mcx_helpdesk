# MCX demo role matrix

Open **Helpdesk → Reports** at `/helpdesk/reports` or **Helpdesk → Operations** at `/helpdesk/operations`. Sales and reporting users can open **Desk → MCX Operations → MCX Role Hub** at `/desk/mcx-role-hub`. A standalone System Manager should use Desk. Native Helpdesk actions and business reports require the corresponding business roles and reference permissions.

The MCX demo uses Frappe roles for server-side authorization and exposes a role-specific launch surface through **MCX Operations → MCX Role Hub**. The Helpdesk Vue application remains the primary ticket and member portal; the MCX pages add the requirement-specific workflows.

## Internal roles

| Role | Frontend entry points | Main activities | Data boundary |
| --- | --- | --- | --- |
| **Agent** | Helpdesk home, Tickets, Knowledge Base, MCX Role Hub, MIS Catalogue | Work assigned/team-visible tickets, reply to members, classify and route, review SLA state, use approved knowledge, create/update permitted Problems and Change Requests | Helpdesk team/assignment visibility. No cross-team ticket access, manager controls, sales-owner data or approval decisions. |
| **Agent Manager** | Support features permitted by assigned roles, Helpdesk Agents/Teams, MCX Ticket Approvals, SLA and escalation settings, MIS reports | Manage queues and agents, review team metrics, approve/reject close/revoke/reassignment requests, maintain SLA/escalation configuration, manage ITIL records | Broad Helpdesk operational access under native permissions. Approval decisions are audited and self-approval is blocked. |
| **Sales User** | MCX Sales Workspace, CRM Leads, Sales Relationship Report, MCX Role Hub | View mapped members, see safe ticket summaries, add scoped internal notes, convert CRM leads, maintain daily agenda, record outcomes and view permitted meetings | Only mapped-member and own-prospect records. No raw ticket reads, cross-owner notes, approval queue or other owners’ private data. |
| **Sales Manager** | Everything in Sales User plus team agenda summary and manager reports | Review aggregate owner outcomes, coach follow-ups, inspect mapped-member pipeline and meetings | Manager aggregates do not expose another owner’s internal note contents. |
| **Report Manager** | MCX Role Hub, native Report Builder and Auto Email Report | Build and schedule permission-aware report delivery where the referenced DocType permissions allow it | Frappe report and referenced DocType permissions remain authoritative. |
| **System Manager** | Permitted configuration sections, Report Builder, Auto Email Report, AI Settings | Configure the platform, create no-code reports, schedule permission-aware delivery, manage settings and inspect workflows granted by business roles | Business data and report access remain subject to Frappe permissions. |

## External roles

| Role | Frontend entry point | Main activities | Data boundary |
| --- | --- | --- | --- |
| **HD Customer** | Helpdesk customer portal (`/helpdesk/home` redirects to the customer portal) | Create tickets, attach files, reply to agent questions, track status and view own history/knowledge base | Own contact/customer membership only. No Desk pages, internal notes, assignments, approvals or MIS. |
| **HD Customer Manager** | Helpdesk customer portal | All HD Customer activities for the customer organization, including organization-member support where native Helpdesk permits it | Organization-scoped portal access; still no internal Desk or MIS access. |

## Frontend access rules

- The **MCX Role Hub** API returns links and activity descriptions only for the current internal role. It does not grant access.
- Every destination still checks Frappe DocType permissions and MCX server-side authorization. Direct URL or RPC use cannot widen the role boundary.
- The **MCX MIS Catalogue** shows all 14 SOW items to eligible internal users, marks unavailable items explicitly, and links only to reports enabled for the current role.
- The standard Helpdesk Vue routes continue to enforce agent versus customer routing. An agent can use `/helpdesk/tickets`; a customer is redirected to the portal ticket route.
- Sales pages use owner-scoped APIs. Sales users never receive raw `HD Ticket` list access through the custom workspace.

## Demo walkthrough

1. Sign in as **Agent** and open **MCX Operations → MCX Role Hub**. Show a team-visible ticket, SLA state, knowledge article and a report.
2. Sign in as **Agent Manager**. Review the queue, approve a lifecycle request, open the ITIL Problem/Change records and inspect management reports.
3. Sign in as **Sales User**. Open **MCX Sales Workspace**, select a mapped member, add an internal note, convert a CRM lead and complete the agenda.
4. Sign in as **Sales Manager**. Show aggregate team outcomes and the owner-scoped Sales Relationship Report.
5. Sign in as **System Manager**. Open Report Builder, Auto Email Report and AI Settings to demonstrate configurable platform controls.
6. Sign in as **HD Customer**. Use the portal to raise a ticket, reply, attach a document and track status. Confirm internal pages are unavailable.

The role hub is a navigation aid. The backend permission model remains the source of truth.

## Client configuration

System Managers can open **MCX Role Hub → Configure launch links** or the Desk list **MCX Navigation Item**. Each item controls its label, section, description, activity text, destination type, destination, order and enabled state, with one or more Frappe roles in **Visible to Roles**. Disabled items disappear from the role hub, and the API validates destinations as internal Desk, Helpdesk, report or DocType targets. The destination's own Frappe permissions remain authoritative.

## Role combinations and report filters

- For a supervisor who handles tickets and maintains articles, use the native HD Agent setup and assign Agent Manager. An isolated Agent Manager role may lack HD Article access. Check effective permissions in Role Permission Manager.
- For Member 360 History, select a Member and date range. This report shows ticket openings, saved communications, comments and tracked status changes visible to your role.
- Agent and Agent Manager have support reports 1–8 plus Meetings Calendar when allowed. Sales User has Sales Relationship Report and Meetings Calendar. Sales Manager also has Daily Agenda and EOD Status. Report Manager manages report definitions and schedules. Grant underlying report and reference access separately.
- System Managers configure links in MCX Navigation Item. A disabled or deleted link stays hidden on sync. A link cannot grant data access.

System Managers can use MCX Reporting Evidence to record review outcomes, retention observations and external operational evidence. These reports do not enforce archiving or legal holds.

## Records governance and telemetry

System Managers can open **MCX Retention Policy**, **MCX Legal Hold**, **MCX Ticket Archive** or
**MCX AI Outcome** from Desk search. Create a policy for a ticket type, set its age in days
after resolution, give it a policy reference, and enable it when ready. The daily scheduler
queues eligible resolved tickets in batches. The archive stores a checksum and a snapshot of
the ticket, communications and comments. Source records and attachment files remain in place.
The scheduler does not purge records or move files to external storage.

Create a legal hold against a ticket with a reason. While active, it prevents new snapshots,
ticket deletion and edits or deletion of directly linked communications, comments and files.
To release it, clear Active and enter a release reason. Desk records the releasing user and time.
This applies to Frappe document operations. It does not protect against database or filesystem
administrators.

AI Effectiveness counts classifications applied, classifications with recorded corrections,
reply drafts generated and drafts inserted. Insertion is not proof of sending. A correction
rate is not model accuracy. Use the evidence register for reviewed accuracy samples.

Channel Health records authenticated failures at supported intake routes and relevant native
Helpdesk email account errors. Connectors can post sanitized failure categories to
`mcx_helpdesk.mcx_helpdesk.telemetry.report_connector_failure` with `channel` and `code`.
Agent Managers and System Managers can submit connector failure events. Site-side events
capture neither contact data nor message payloads. Failures before reaching the site require
connector reporting.

## Ticket deletion

System Managers can choose allowed roles in **MCX Ticket Deletion Settings**.
The site currently allows System Manager. A listed role applies to internal users
who can already read the ticket. Administrator retains access. Helpdesk confirms
the action before submitting it. The server checks the current role, legal holds,
child tickets and Frappe document links before allowing deletion.
