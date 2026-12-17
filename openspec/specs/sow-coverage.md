# SOW coverage and acceptance

Source is the supplied SOW.docx, sections 1 through 3.4 and its architecture image. The excerpt references Section 8 and several RFP sections whose text was absent. Coverage below tracks demo evidence. An implementation candidate needs a passing role-based run before it receives acceptance.

## Verified baseline

- The local web server returned HTTP 200 for /helpdesk/ on port 8001 with Host mcx.site.
- The live app registry contains Frappe, ERPNext, Telephony, Helpdesk, HRMS, India Payroll, Payments, LMS, MCX HRMS, MCX Learning AI, India Compliance, CRM, Wiki and Insights.
- MCX Helpdesk is bench-registered and absent from the live site app registry. The site has 516 Helpdesk tickets.
- Its existing local checkout has uncommitted and untracked work spanning lifecycle, CRM, SLA and reporting. The attached worktree starts from f749841. Treat the existing work as implementation candidates and preserve it.

## Functional acceptance matrix

| SOW 3.1 | Phase | Demo acceptance |
| --- | --- | --- |
| 1 ITIL | 3 | Exercise distinct incident, request, problem, change and knowledge records. Link incidents to problem and show the approved change and measurable SLA. |
| 2 Multichannel | 2 | Create exactly one ticket and acknowledgement per source event from portal, email, phone and API. Replay input and simulate an adapter failure and recovery. Demonstrate configured identity controls where available. |
| 3 Routing | 2 | Route a fixture for each tier using department, issue and sub-issue, then save an authorized override with rationale and history. |
| 4 Lifecycle | 3 | Reassign, close and revoke with a required reason and approval when configured. Route a child cross-team and exercise conditional parent closure. |
| 5 TAT | 3 | Cross a business-hours boundary and exercise imminent breach and L1–L5 alerts with a controlled clock. Verify recurring jobs avoid duplicates. |
| 6 Member portal | 2 | Submit with a private attachment, track, respond and receive status updates as a member. Verify a second member cannot read the ticket or file. |
| 7 Sales and prospects | 4 | Show only mapped members to the sales owner and log a comment. Create a lead, log activity and convert to a member with retained history. |
| 8 Agenda and meetings | 4 | Generate a morning queue from breaches, follow-ups and meetings. Set EOD outcomes and verify supervisor summary, reminder and test calendar invitation. |
| 9 Masking and downloads | 5 | Compare restricted and authorized users in list, detail, report, print, download and document APIs. Audit views and blocked export attempts. |
| 10 Resolution log | 5 | Record messages, transitions and approvals, verify the hash chain, test edit/delete denial across roles, and show a local SIEM receiver. Verify integrity detection with a synthetic altered copy. |
| 11 Retention | 5 | Archive an expired fixture, preserve a legal-hold fixture, and retrieve archived work as an authorized user. Document production archival policy decision points. |
| 12 AI replies | 6 | Show three grounded replies using authorized synthetic resolutions and FAQs, accept/edit/dismiss, record feedback and demonstrate local inference or identify the deterministic demo fallback. |
| 13 Historical porting | 6 | Preview mappings, reject invalid rows, import a synthetic history sample and replay it without duplicates. Verify supported CSV, Excel, SQL export and API adapters or show a named dependency. |
| 14 Knowledge | 6 | Draft, review, publish and revise a circular as permitted roles. Test search visibility and a grounded retrieval result. |
| 15 MIS | 7 | Reconcile the 14 catalogue entries below against seeded rows. Build a custom view, schedule delivery to the demo sink and verify authorized PDF/XLSX/CSV. |
| 16 RCA | 7 | Record a failed-channel incident, preliminary and full RCA targets, and demonstrate corrective/preventive actions through closure. |
| 17 Fulfilment | 7 | Exercise terminal onboarding, OTP reset, approval-gated demo credentials and UCC lookup with simulated target-system responses. |
| 18 Commodity tiers | 2 | Route CTCL/UCC, margin/MTM and WRS/delivery examples to the correct operating tier and verify the queue SLA. |
| 19 Location and access | 5 | Verify role and location-policy behavior with simulated allowed/denied locations. Record production MFA/SSO and network prerequisites. |
| 20 Licensing | 8 | Add a synthetic user to each demo persona without an app seat gate and retain a disabled account for audit. Commercial verification requires contract review. |
| 21 Chatbot and CSAT | 6 | Answer with a permitted article, hand off an unresolved query, and persist one post-closure satisfaction response. |

## MIS catalogue

Expected pass for each report is reconciliation against known seeded records, including empty filters and applicable role restrictions.

| SOW 3.2 | Report | Reconcile |
| --- | --- | --- |
| 1 | Ticket volume and trend | Channel, department, issue/sub-issue and tier totals by date grain. |
| 2 | SLA compliance | Response and resolution buckets by severity. |
| 3 | Escalation and breach | Level, cause and department counts. |
| 4 | Ageing and backlog | Open-only age buckets and owner totals. |
| 5 | Team workload | Assigned volume, throughput and turnaround. |
| 6 | Member 360 | Member/prospect tickets, replies and meetings with authorized access. |
| 7 | Top issues and repeat queries | Frequency and FAQ candidate totals. |
| 8 | Revoked and child tickets | Reasons, approvers, outcomes and child department/status. |
| 9 | Sales relationship | Mapped-member issues and prospect pipeline. |
| 10 | Agenda and EOD | Planned and completed item totals. |
| 11 | Meetings | Upcoming and past meetings plus follow-ups. |
| 12 | Audit, access and retention | Audit events, masking exceptions, archive state and legal holds. |
| 13 | AI effectiveness | Classification corrections, suggestion exposures and acceptances. |
| 14 | Incidents, RCA and channel health | Per-channel ingestion/failure totals, RCA deadlines and action status. |

## Infrastructure and service commitments

Phase 8 demonstrates the DC/DR story, backup and restore, recovery drill, local-only inference, monitoring, SOC integration points, RBAC/MFA, release hardening and the 24/7 support and hypercare process with synthetic evidence. RPO of 15 minutes and RTO of four hours are SOW targets requiring timed drill evidence on target infrastructure. SEBI, CERT-In, CII and DPDP references are SOW obligations and scenarios for policy-owner review. The five-year AMC and Section 8 provisions need commercial and operational evidence.

## Live installed app checks

MCX HRMS reports 65 of 65 checks passing. MCX Learning AI reports enabled recommendations, path curation and assistant features, with no model provider configured. These are HR/LMS checks separate from service-desk SOW coverage.
