# MCX demo implementation phases

Run one phase at a time. Mark a phase accepted only with test evidence, gstack and Frappe review findings resolved, and a rerun of any previously failing check. For UI changes, include Playwright visual comparisons and role-based normal, empty, loading and retry states. Record semantic tokens, keyboard behavior, mobile layout and contrast in the review. Keep credentials, existing records and external delivery outside fixture runs. Use synthetic member, second member, agent, supervisor, sales and compliance users.

1. **Safe activation** — Verify runtime and preserve the existing working tree. Remove automatic destructive cleanup and global mailbox reassignment from the candidate install/migrate path. Validate with a disposable site, including a pre-existing record and mailbox, then validate activation with its dependencies.
2. **Intake and member journey** — Trace native Frappe entry points. Exercise one incident through each channel with replay, acknowledgement, cross-member isolation, and tier routing.
3. **Agent lifecycle and service levels** — State transitions, revocation approval, child/parent concurrency, ITIL records, business-hours milestones, and scheduler retries.
4. **Sales and work planning** — Mapped access, prospect conversion, agenda aggregation, meeting reminders and EOD summary.
5. **Data protection** — Enforce server-side masking, export and download authorization. Prove event append/verification, retention and legal holds.
6. **Knowledge and AI** — Approved content and permission-aware retrieval, synthetic migration dry run, top-three reply suggestions, feedback, chatbot and CSAT.
7. **Operations and management** — Reconcile all fourteen reports, build and schedule a report, then demonstrate fulfilment and channel-failure RCA.
8. **Demo release** — Rehearse in browser across roles and viewports. Demonstrate external-system stand-ins, infrastructure diagrams and drill/support runbooks. Activate only a reviewed build and confirm the named site routes afterwards.

## Phase 1 design

The existing shared sync runs from install, migrate and legacy patches. Remove automatic deletion, legacy-team disabling and broad mailbox rewiring at this shared boundary. Use Frappe patch/install transaction ownership. Keep explicit maintenance tooling available for authorized cleanup. Use an explicit demo seed opt-in rather than creating seeded accounts on ordinary installation. Existing workspace changes require integration review before deploying the candidate to the site.
