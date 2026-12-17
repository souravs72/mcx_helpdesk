# Phase 1 review evidence

Measured in a disposable MariaDB and Redis bench with Frappe 16.61, Telephony and Helpdesk 16.3. MCX Helpdesk installed, then migrated twice. The same existing legacy-subject ticket, unrelated incoming mailbox routing, Helpdesk default priority and unpublished FAQ survived all three checks. Neither manual seed entry point ran without explicit demo opt-in, no default demo agent was created, and the expected custom field was installed.

- The regression suite ran four tests. The committed baseline failed the destructive cleanup, implicit configuration and demo opt-in checks. The candidate passed.
- Frappe Semgrep rules at 81a6e3d ran 37 rules on 10 Python files with zero findings after fixes. Ruff passed.
- Independent gstack-style and Frappe review found unsafe document deletion, implicit configuration, overbroad report grants, external demo identities and hard-coded account passwords. The candidate removes those install-side effects, protects existing FAQs and uses unique initial credentials for demo accounts. It also removes the malformed Frappe field export that prevented installation. The same field remains managed by valid fixtures and the existing sync.
- Escalation policy setup and opt-in demo data usability need role-based coverage in the relevant workflow phases. The live mcx.site registry remains the deploy baseline. The installed synthetic candidate is separate from the active bench checkout, whose in-progress changes need integration.
- No frontend code was changed in this increment. Browser acceptance for the ticket workflow remains a phase 2 gate.

## Rerun

Run `python -m unittest mcx_helpdesk.setup.test_setup_safety` from the candidate checkout using the Frappe bench Python. For the database control, provision a synthetic Frappe site with Telephony and Helpdesk and set `mute_emails` and `pause_scheduler`. Run `verify/activation_fixture.py SITE seed` from that bench's `sites` directory before installing MCX Helpdesk, then run the same script with `check` after installation and after each migration. Put the candidate app on that bench's app import path. The fixture refuses to target a regular site.
