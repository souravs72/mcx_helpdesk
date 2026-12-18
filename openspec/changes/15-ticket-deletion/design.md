# Configurable ticket deletion

Add a System Manager settings form with an explicit role allowlist. Administrator
retains access. A configured role may delete only a ticket it can already read.
Expose that same decision in the Helpdesk ticket detail response and enforce it
again at deletion time, including normal Desk and API document deletion.

Use normal Frappe link validation. Keep the existing hold and child ticket guards.
The Helpdesk confirmation stays in place. Enable System Manager on mcx.site only.
