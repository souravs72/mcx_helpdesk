app_name = "mcx_helpdesk"
app_title = "MCX Helpdesk"
app_publisher = "Ascra Technologies LLP"
app_description = "Helpdesk customizations"
app_email = "sourav@clapgrow.com"
app_license = "mit"

required_apps = ["helpdesk"]
app_include_css = ["/assets/mcx_helpdesk/css/showcase.css"]
extend_bootinfo = "mcx_helpdesk.setup.branding.brand_desk"
doctype_js = {
	"Navbar Settings": "public/js/navbar_branding.js",
	"Installed Applications": "public/js/app_labels.js",
	"Website Settings": "public/js/website_branding.js",
}
update_website_context = "mcx_helpdesk.website.update_context"

fixtures = [
	{"dt": "Client Script", "filters": [["name", "=", "MCX Report Manager Reference"]]},
	{
		"dt": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"HD Ticket-sub_issue_type",
					"HD Customer-mcx_sales_owner",
					"HD Customer-mcx_crm_organization",
					"HD Customer-mcx_source_crm_lead",
				],
			]
		],
	},
	{
		"dt": "Property Setter",
		"filters": [
			[
				"name",
				"in",
				[
					"HD Ticket-ticket_type-label",
					"HD Ticket-agent_group-label",
					"HD Team-team_name-label",
				],
			]
		],
	},
	{
		"dt": "HD Form Script",
		"filters": [["name", "=", "Field Dependency-ticket_type-sub_issue_type"]],
	},
	{"dt": "HD Ticket Template", "filters": [["name", "=", "Default"]]},
	{
		"dt": "HD Sub Issue Type",
		"filters": [
			[
				"sub_issue_name",
				"in",
				[
					"Order Rejection",
					"Price Mismatch",
					"Settlement Delay",
					"Payout Pending",
					"Login Issue",
					"Password Reset",
					"System Outage",
					"Regulatory Filing",
					"KYC Update",
				],
			]
		],
	},
	{
		"dt": "HD Ticket Type",
		"filters": [
			[
				"name",
				"in",
				[
					"Trading - Order Entry",
					"Trading - Margin Query",
					"Clearing - Settlement",
					"Clearing - Payout",
					"IT - Portal Access",
					"IT - System Downtime",
					"Compliance - Reporting",
					"Compliance - KYC",
				],
			]
		],
	},
	{
		"dt": "Translation",
		"filters": [
			[
				"source_text",
				"in",
				[
					"Team",
					"Teams",
					"Team Name",
					"Ticket Type",
					"Tickets by Team",
					"Tickets by Type",
					"No Team",
					"No team data",
					"Tickets will be grouped by team once available.",
					"No ticket type data",
					"Tickets will be categorized by type once created.",
					"Percentage of total tickets by team",
					"Total tickets by team",
					"Percentage of total tickets by type",
					"Total tickets by type",
				],
			]
		],
	},
]

after_install = "mcx_helpdesk.setup.sync.after_install"

after_migrate = ["mcx_helpdesk.setup.sync.after_migrate"]

override_whitelisted_methods = {
	"helpdesk.api.ticket.delete_ticket": "mcx_helpdesk.api.ticket.delete_ticket",
	"helpdesk.api.dashboard.get_dashboard_data": "mcx_helpdesk.api.dashboard.get_dashboard_data",
	"helpdesk.api.article.search": "mcx_helpdesk.api.article.search",
	"helpdesk.helpdesk.doctype.hd_ticket.api.get_one": "mcx_helpdesk.api.ticket.get_one",
}

# Desk UI: override Helpdesk Vue files from desk/overrides/ at build time.
# Run: bench build --app mcx_helpdesk

extend_doctype_class = {
	"HD Ticket": ["mcx_helpdesk.mcx_helpdesk.ticket_status.NativeInboundReplyContext"],
}

after_request = ["mcx_helpdesk.mcx_helpdesk.telemetry.after_request"]

doc_events = {
	"Error Log": {"after_insert": "mcx_helpdesk.mcx_helpdesk.telemetry.record_mail_error"},
	"File": {
		"validate": "mcx_helpdesk.mcx_helpdesk.governance.guard_activity_edit",
		"on_trash": "mcx_helpdesk.mcx_helpdesk.governance.guard_deletion",
	},
	"Communication": {
		"validate": "mcx_helpdesk.mcx_helpdesk.governance.guard_activity_edit",
		"on_trash": "mcx_helpdesk.mcx_helpdesk.governance.guard_deletion",
	},
	"Comment": {
		"validate": "mcx_helpdesk.mcx_helpdesk.governance.guard_activity_edit",
		"on_trash": "mcx_helpdesk.mcx_helpdesk.governance.guard_deletion",
	},
	"ToDo": {
		"before_insert": "mcx_helpdesk.mcx_helpdesk.lifecycle_approval.validate_native_ticket_assignment",
		"before_save": "mcx_helpdesk.mcx_helpdesk.lifecycle_approval.validate_native_ticket_assignment",
		"before_trash": "mcx_helpdesk.mcx_helpdesk.lifecycle_approval.validate_native_ticket_unassignment",
	},
	"HD Ticket": {
		"before_validate": [
			"mcx_helpdesk.mcx_helpdesk.child_tickets.validate_parent_ticket",
			"mcx_helpdesk.mcx_helpdesk.ticket_classifier.classify_ticket",
			"mcx_helpdesk.mcx_helpdesk.ticket_status.validate_reopen_reason",
			"mcx_helpdesk.mcx_helpdesk.lifecycle_approval.validate_ticket_status_change",
		],
		"after_insert": [
			"mcx_helpdesk.mcx_helpdesk.telemetry.track_classification",
			"mcx_helpdesk.mcx_helpdesk.ticket_classifier.maybe_send_portal_acknowledgement",
			"mcx_helpdesk.mcx_helpdesk.workflow_engine.on_ticket_created",
		],
		"on_trash": [
			"mcx_helpdesk.mcx_helpdesk.ticket_deletion.require_ticket_delete_permission",
			"mcx_helpdesk.mcx_helpdesk.governance.guard_deletion",
			"mcx_helpdesk.mcx_helpdesk.child_tickets.validate_parent_has_no_children",
		],
		"on_update": [
			"mcx_helpdesk.mcx_helpdesk.telemetry.track_correction",
			"mcx_helpdesk.mcx_helpdesk.ticket_classifier.record_routing",
			"mcx_helpdesk.mcx_helpdesk.child_tickets.on_ticket_update",
			"mcx_helpdesk.mcx_helpdesk.escalation.on_ticket_update",
			"mcx_helpdesk.mcx_helpdesk.workflow_engine.on_ticket_updated",
			"mcx_helpdesk.mcx_helpdesk.sla_alerts.reset_risk_on_ticket_close",
			"mcx_helpdesk.mcx_helpdesk.ticket_status.queue_requester_status_email",
		],
	},
	"HD Customer": {
		"before_validate": "mcx_helpdesk.mcx_helpdesk.sales_workspace.validate_customer_sales_owner",
	},
}

has_permission = {
	"HD Ticket": "mcx_helpdesk.mcx_helpdesk.child_tickets.has_permission",
	"MCX Ticket Approval": "mcx_helpdesk.mcx_helpdesk.lifecycle_approval.approval_has_permission",
	"MCX Sales Ticket Note": "mcx_helpdesk.mcx_helpdesk.sales_workspace.note_has_permission",
	"MCX Sales Conversion": "mcx_helpdesk.mcx_helpdesk.sales_workspace.conversion_has_permission",
	"MCX Daily Agenda": "mcx_helpdesk.mcx_helpdesk.daily_agenda.agenda_has_permission",
}

permission_query_conditions = {
	"MCX Ticket Approval": "mcx_helpdesk.mcx_helpdesk.lifecycle_approval.approval_query_conditions",
	"MCX Sales Ticket Note": "mcx_helpdesk.mcx_helpdesk.sales_workspace.note_query_conditions",
	"MCX Sales Conversion": "mcx_helpdesk.mcx_helpdesk.sales_workspace.conversion_query_conditions",
	"MCX Daily Agenda": "mcx_helpdesk.mcx_helpdesk.daily_agenda.agenda_query_conditions",
}

scheduler_events = {
	"daily": ["mcx_helpdesk.mcx_helpdesk.governance.schedule_archives"],
	"cron": {
		"*/5 * * * *": [
			"mcx_helpdesk.mcx_helpdesk.sla_alerts.process_proactive_sla_alerts",
		],
		"*/15 * * * *": [
			"mcx_helpdesk.mcx_helpdesk.escalation.process_sla_breach_escalations",
		],
	}
}
