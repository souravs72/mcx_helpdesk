# Portal closure and requester updates

The Studio portal submits the native Closed status, with feedback when required. Restore that path for the authenticated non-agent requester of a top-level ticket. Staff continue to use the reasoned lifecycle action and configured approvals. Keep native document validation and authorization.

Queue requester email when a ticket is resolved, closed, or reopened. Use the customer-facing status label. Keep internal ticket content out of the message. Respect Helpdesk's email workflow setting and let the existing feedback email cover a transition when it already sends.

## Verification

- [x] Close the requester's ticket through the native update API with agent approval enabled. Verify that a different requester cannot close the ticket and that a staff close without a reason is rejected.
- [x] Confirm exactly one requester email job is scheduled after commit for portal closure, with enqueueing mocked.
- [ ] Verify inbox delivery after deployment using a controlled recipient.
