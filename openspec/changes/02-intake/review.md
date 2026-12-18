# Intake review evidence

## Passed on the isolated MariaDB bench

- API and simulated phone events created native tickets. The same event replayed to the existing ticket, while a changed payload was rejected.
- Two concurrent authenticated HTTP requests committed one ticket and one Email Queue record. A refused SMTP connection left the queue retryable. After recovery, the loopback recipient received one acknowledgement containing the ticket number. The original replay test reliably reproduced a stale MariaDB snapshot returning 404. A locking read fixed it.
- Native Frappe email ingestion reused the same ticket for an RFC 822 message replay. Native member portal submission ran its acknowledgement hook. Role checks allowed the owning member to read an integrated ticket and denied an unrelated member.
- The matching Trading SLA applied after classification. A matching workflow ran, and a workflow with a deliberately failed action rolled back its changes without losing the ticket.
- The independent review flagged transaction ownership, contact boundaries, SLA selection and acknowledgement evidence. Workflow actions now run under a savepoint. Templates render scalar ticket fields in a sandbox that has no loader or site globals. Native Frappe queues mail in the request transaction and registers immediate transport after commit.
- The runtime tests used synthetic data and a loopback-only SMTP sink. The email renderer logged upstream CSS parser warnings while generating the message.

## Open checks

The commodity cases routed to Trading, Risk and Logistics with the selected office tier. Agent reassignment cleared a stale sub-issue and added an internal routing note. An owning member read the native ticket detail but could not view the routing note. Muted Playwright verified the current Studio portal on desktop and mobile, submitted a member reply and synthetic file on each, verified the reply rendered after reload, and verified that closing the ticket persisted. The phone path uses a local relay stand-in. Production CTI and SSO/MFA require target integration tests. The simulated phone event uses the integration endpoint with a source event ID. A provider connector needs an authenticated source and a verified caller-to-Contact mapping. The existing bench branch and working tree still require an integration pass before activation on mcx.site.

Run `verify/run-smoke.sh /absolute/path/to/frappe-bench intake` from the app worktree to rerun disposable install, migrations, intake and loopback-recovery checks.

## Frontend build

The isolated copy of the user’s active frontend snapshot builds with Vite, including the child-ticket panel and live queue. The committed baseline overlays on this branch fail on a removed Tailwind utility in Dashboard.vue. The existing frontend edits need to be integrated with the verified backend before browser UAT or site activation.
