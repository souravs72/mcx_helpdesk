# MCX Helpdesk

Custom Frappe app extending [Frappe Helpdesk](https://github.com/frappe/helpdesk) for MCX-style multi-level ticket classification and email routing.

## Features

- **Multi-level classification**: Department (`agent_group` / HD Team), Issue Type (`ticket_type`), Sub Issue Type (`sub_issue_type`)
- **Email auto-classification**: Parses `[TEAM:…][TYPE:…][SUB:…]` tags and keyword rules from inbound emails
- **Assignment routing**: Uses native HD Team assignment rules (round-robin per department)
- **Cascading filters**: Sub Issue Type filtered by Issue Type on the ticket form
- **UI relabeling**: Team → Department, Ticket Type → Issue Type (Property Setters, Translations, dashboard API)
- **Desk UI overrides**: Custom Dashboard, ticket form, detail views and the internal MCX navigation links live in `desk/overrides/` and are applied at **build time** without modifying the Helpdesk app source
- **Role-based demo navigation**: The standard Helpdesk shell links internal users to MCX Role Hub and MIS Reports; `MCX Navigation Item` records let System Managers choose labels, roles, targets, sections, order and enabled state without code

## Requirements

- Frappe v16+
- Helpdesk app (`required_apps` in hooks)

## Install

```bash
bench get-app https://github.com/souravs72/mcx_helpdesk
bench --site your.site install-app mcx_helpdesk
bench --site your.site migrate
```

### Production vs demo

| Behaviour | Production (default after upgrade) | Demo (explicit opt-in) |
|-----------|-----------------------------------|------------------------------|
| Custom fields, labels, masters | Yes — every install/migrate | Yes |
| Demo users / passwords | No | Yes (on `install-app` only) |
| Incoming mailbox routing | Configured per mailbox | Configured per mailbox |
| HD Teams with demo agents | No — create your own | Yes |

Enable automatic demo seed on a disposable demo site by adding to `site_config.json` before installation:

```json
{
  "mcx_helpdesk_demo_mode": true
}
```

Re-run demo seeding manually on a site with this setting enabled:

```bash
bench --site your.site execute mcx_helpdesk.setup.demo.setup_demo_site
```

## Sync architecture

Following ERPNext/Telephony patterns:

- **`sync_mcx_helpdesk()`** — production-safe, idempotent; runs on install and every migrate
- **`setup_demo_site()`** — demo users, teams, email; runs only on `after_install` when demo mode is enabled
- **Patches** — versioned under `patches/v1_0/`, listed in `patches.txt` with `[post_model_sync]`
- **Fixtures** — tightly filtered exports (Custom Field, Property Setters, masters, translations)

Export fixtures after site changes:

```bash
bench --site your.site export-fixtures
```

## Email subject format

Put **classification tags in the subject** (recommended) or on the **first line of the email body**. Tags are stripped from the stored ticket subject.

### Full format (sets all fields)

```
[DEPT:IT][TYPE:Portal Access][SUB:Password Reset] Unable to login to portal
```

### Tag reference

| Tag | Sets field | Example value | Notes |
|-----|------------|---------------|-------|
| `[DEPT:…]` or `[TEAM:…]` | Department | `IT`, `Trading`, `Clearing`, `Compliance` | Must match an **HD Team** name on your site |
| `[TYPE:…]` | Issue Type | `Portal Access` | Partial match OK → e.g. `IT - Portal Access` |
| `[SUB:…]` | Sub Issue Type | `Password Reset` | Partial match; filtered by Issue Type |

### Ready-to-send examples

**IT login issue (keyword fallback also works without tags):**
```
Subject: [DEPT:IT][TYPE:Portal Access][SUB:Password Reset] Unable to login to member portal

Body:
Dear Support,
I cannot reset my password on the trading portal.
Regards,
Member
```

**Trading order rejection with a department and issue:**
```
Subject: [DEPT:Trading][TYPE:Order Entry][SUB:Order Rejection] Order rejected on MCX

Body:
My order ORD-9921 was rejected. Please investigate.
```

**Tags in body instead of subject:**
```
Subject: Login problem on portal

Body:
[DEPT:IT][TYPE:Portal Access][SUB:Login Issue]

I am unable to sign in since this morning.
```

### Keyword-only (no tags)

If you omit tags, the system matches keywords in subject + body:

| Keywords in email | Auto-routed to |
|-------------------|----------------|
| login, password, portal access | IT → Portal Access → Login Issue |
| system down, outage, downtime | IT → System Downtime → System Outage |
| settlement, clearing delay | Clearing → Settlement |
| payout, payment pending | Clearing → Payout |
| order reject, order entry | Trading → Order Entry |
| margin, price mismatch | Trading → Margin Query |
| kyc | Compliance → KYC |
| regulatory, compliance report | Compliance → Reporting |

### Prerequisites on your site

1. **Departments** — create HD Teams (Trading, Clearing, IT, Compliance) with agents
2. **Customers** — link authenticated member contacts through native Helpdesk customer membership.
3. **Agents** — configure a native assignment rule for each participating team.
4. **Email account** — incoming mail appended to **HD Ticket** (IMAP INBOX)

## API and phone receipt adapter

Authenticated Helpdesk Agent Managers can send a POST to `/api/method/mcx_helpdesk.api.intake.create_ticket` with `channel` (`API` or `Phone`), `event_id`, `contact` (the existing Frappe Contact name), `subject`, and `message`. The operator requires Helpdesk ticket creation and read access to the selected Contact. Configure acknowledgement sending through the Helpdesk email queue.

Keep the same service user, channel and source event ID on retries. The adapter returns the ticket number and whether it created a new ticket. A changed request using the same event identity reports a validation error. A CTI connector can use this endpoint with a provider call ID once it verifies the source event and resolves the caller to an authorized Contact.

Workflow messages can use the standard ticket fields exposed by the app, such as `doc.name`, `doc.agent_group`, `doc.priority`, and `doc.mcx_sla_risk_pct`. Use those values in inline templates.

## Development

```bash
python -m compileall -f mcx_helpdesk
ruff check mcx_helpdesk
bench --site your.site run-tests --app mcx_helpdesk
```

### Desk UI overrides

MCX customizes Helpdesk Vue pages from this app only — **never edit `apps/helpdesk/desk/src` directly**.

| Override | Helpdesk path |
|----------|----------------|
| Dashboard | `@/pages/dashboard/Dashboard.vue` |
| New ticket | `@/pages/ticket/TicketNew.vue` |
| Ticket details tab | `@/components/ticket-agent/TicketDetailsTab.vue` |

Add a file under `desk/overrides/` mirroring the Helpdesk `@/` path (e.g. `desk/overrides/pages/dashboard/Dashboard.vue`).

Use `@/` imports inside override files (not `./Relative.vue`) so the build-time staging step resolves dependencies correctly.

Build after UI changes (`mcx_helpdesk` must be built **after** `helpdesk` in `sites/apps.txt`):

```bash
bench build --app mcx_helpdesk
# or
./apps/mcx_helpdesk/scripts/apply_helpdesk_ui.sh
```

Local dev with overrides:

```bash
cd apps/mcx_helpdesk && yarn dev
```

Backend API overrides use Frappe hooks (`override_whitelisted_methods` in `hooks.py`).

## License

MIT
