# MCX demo rehearsal

Tested on mcx.site:8001 on 19 December 2026. Use separate sessions for each profile. Counts describe the site's permissions during verification. A route check opens a view and checks for load, permission and duplicate sidebar errors. It does not validate every value or action in that view.

| Role | Staff routes | Report results | Demonstration |
| --- | ---: | ---: | --- |
| System Manager | 45 | 17 | Open the archive, retention policy and active hold. Confirm a held ticket cannot be deleted. Delete only a separate disposable ticket. |
| Agent | 23 | 14 | Rename a member ticket. Open AI Assist on the practice terminal ticket, summarize, suggest and insert a draft. Leave it unsent. |
| Agent Manager | 29 | 14 | Inspect the request and approve. Follow the ticket link to verify resolution. |
| Sales User | 10 | 2 | Select the assigned brokerage, add an internal note on an open ticket and complete its agenda item. Verify read-only history after resolution. |
| Sales Manager | 11 | 3 | Check the owner's completion in Team outcomes and open the agenda report. |
| Report Manager | 5 | 0 | Use Workspace to administer Report Builder and scheduled reports. Create, edit and delete a temporary nonstandard report. No email delivery is required. |
| Member | Portal | — | Create a ticket and verify resolution. Check that internal sales notes are absent. |
| Member Manager | Portal | — | Read the organization's member ticket and its final status without internal notes. |

## Rehearsal evidence

- The member created ticket 0580. An agent edited it. The sales owner added a note and recorded Done. The requester was denied a decision. The supervisor approved MCX-APR-00004 and both portal profiles saw Resolved.
- Automatic close approval was off. The live request used the showcase fixture pattern. A separate isolated test enabled approval in process, requested a decision, retried the same request, rejected it, requested again and approved it. The test rolled back its records. CRM lead conversion and duplicate prevention also ran in a rolled-back transaction.
- Temporary reports were removed. The native report form was driven through Frappe's client form API and Save button, with deletion using the report manager's authenticated Frappe client. The schedule list was opened without sending any reports.
- The original walkthrough approval remained pending. Its archive and legal hold were intact. The deletion check used separate disposable tickets and a temporary hold.
- Disabled the site-specific Priority → SLA field dependency because its empty mapping generated invalid JavaScript. Set valid mappings before re-enabling it in Helpdesk. No automatic approval or deletion roles were changed.
