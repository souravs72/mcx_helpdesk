# Helpdesk navigation checks

Run the MCX build from the app directory with `npm run build`. Clear the target site's cache. Use a fresh browser context per account. Keep native Desk permissions enabled.

1. Open `/helpdesk/operations`. Check the role and open Records. Compare the links with readable, non-child DocTypes in the MCX Helpdesk module. Check that single settings open directly.
2. Find Ticket Approval, open a pending approval, and confirm the supervisor actions appear. Copy the address into another tab with the same identity. Use Back to return to the list. Leave the decision unchanged.
3. Open Reports and check the permitted catalogue. Change Ticket Volume and Trend to Weekly, refresh the outer URL and check the selection. Open Member 360 with an authorized customer and Ticket Summary with dates.
4. Open the demo walkthrough as Administrator, switch to Agent Manager with a reason and verify the identity and approval in the outer Helpdesk session. Use separate test sessions for role checks.
5. Confirm agents, supervisors, sales users, sales managers and report managers cannot open ticket deletion settings. Check that customer accounts are redirected to the configured portal. Report managers should see report administration through Workspace without gaining MIS access.
6. Repeat on a narrow viewport. Check the Helpdesk menu, single navigation area, keyboard focus, empty search results, denied links and browser history. Scroll wide tables inside the report.

Native forms and reports run in a same-origin frame. Keep Desk framing restricted to same-origin clients. Recheck the sidebar and mobile navigation selectors when upgrading Frappe. The browser Navigation API mirrors native filter changes in supported browsers.
