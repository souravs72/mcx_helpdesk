# Agent lifecycle and service levels

Start with the SOW's revoke action, reopening a resolved ticket. Reuse Helpdesk's configured reopen status, native transition and SLA processing. Require a reason on agent-initiated reopening whether the caller uses the MCX action or attempts a direct status edit. Preserve the native reopen-on-reply workflow. On sites that require supervisor authorization, require an active Agent Manager. Record a private system note in the request transaction and preserve Helpdesk's version history.

Verification uses two synthetic roles, a closed ticket, a missing reason and a successful supervisor action. Preserve ticket and SLA status on a rejected action. Keep the full phase open for approval queues if required, child/parent links and closure policy, L1–L5 business-hour escalations and incident/problem/change relationships.

## Evidence and open gates

The isolated lifecycle test rejected a blank reason, direct Open and Paused transitions, and the equivalent workflow field change. It required supervisor authorization when enabled, wrote one internal reopen note, and preserved both a Website User's native reply on a Resolved ticket and a genuine inbound email to a Closed ticket even when processed under a supervisor's session. An authorized supervisor acts directly in this slice. A request/approval queue, child ticket closure policy, escalation tier coverage and incident/problem/change records remain open.
