# MCX showcase on mcx.site

Start in **MCX Demo Walkthrough** from the Role Hub. It links the active approval, archive and hold records. The ticket IDs in this guide refer to the original showcase fixtures. In a presenter session with native User impersonation permission, choose a role and click
**Switch to** that role. Enter a reason such as “MCX demo walkthrough.” Frappe replaces
the browser session with the demo identity. Sign out and back in as the presenter to choose another role.
Demo accounts have random passwords and use the reserved domain
`mcx-showcase.example.test`. They follow the site's existing role and team policies.

| Role | Demo user | Walkthrough |
|---|---|---|
| Agent | `agent@mcx-showcase.example.test` | Open Helpdesk ticket 0562. Use AI Assist to summarize it, suggest a reply and insert it in the editor. Open Reports and select Member 360 History for MCX Showcase Brokerage. |
| Agent Manager | `supervisor@mcx-showcase.example.test` | Open Helpdesk Operations → Lifecycle approvals → MCX-APR-00001. Review the synthetic request on ticket 0563. Approving or rejecting consumes the pending example. Problem MCX-PRB-00001 and change MCX-CHG-00001 link the practice order issue. |
| Sales User | `sales@mcx-showcase.example.test` | Open Sales Workspace. Show the mapped member, the settlement meeting and the prospect in CRM Leads. |
| Sales Manager | `sales-manager@mcx-showcase.example.test` | Open Sales Workspace → Team outcomes and the Sales reports catalogue. |
| Report Manager | `report-manager@mcx-showcase.example.test` | Open Desk → MCX Role Hub → Report Builder or Scheduled reports. |
| HD Customer | `member@mcx-showcase.example.test` | Open the customer portal and review ticket 0563 and the member's other showcase tickets. |
| HD Customer Manager | `member-manager@mcx-showcase.example.test` | Open the portal and review the organization's showcase tickets. |
| System Manager | Existing authorized site account | Open Desk → MCX Role Hub → Records governance. Inspect archive 0564, the active hold on ticket 0565, and the MCX Showcase Retention policy. Open MCX MIS Catalogue for AI Effectiveness, Audit, Access and Retention, and Incident, RCA and Channel Health. |

Select the current date range in the reports. Filter the AI report to **MCX AI Outcome**
and the channel report to **Phone** to find the corresponding examples. Use a narrow date
or department filter for operational reports that also include existing site activity.

The live AI ticket retains its observed classification and an editor insertion event.
It was moved to the showcase support team so the demo agent can open it. The close
request and the channel recovery observation were seeded as synthetic evidence. The
site's approval requirements were preserved. Queueing the showcase archive policy runs
the normal worker, which skips the held ticket and existing snapshots. Releasing the
showcase hold requires a reason and makes ticket 0565 eligible for the next archive run.

**Start a new run** in the walkthrough creates three fresh synthetic tickets for approval, archive and hold. Existing records remain available for audit and the walkthrough updates its links. The AI, sales and reporting examples are reused.

## Before presenting

Open **Demo Walkthrough** as the presenter. **Demo readiness** shows whether the
current approval is pending, the archive exists and the hold is active. Start a new
run if you have already used a decision or released the hold. The Reports page in
Helpdesk lists only reports you can open. The Desk MIS Catalogue retains the full
SOW inventory.

The settlement follow-up is a private native Meeting. Demonstrate it using the
Sales User identity. Member 360 History needs a member filter, and Daily Agenda
and EOD Status needs an agenda date.

The demo uses live AI and a local database archive. Archive snapshots preserve the
ticket and captured conversation records. A production rollout requires client review
of retention periods, external storage, immutable audit requirements, and AI data handling.
