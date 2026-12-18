// Copyright (c) 2026, Ascra Technologies LLP and contributors
// For license information, please see license.txt

frappe.query_reports["Revoked Tickets and Child-Ticket Tracker"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_days(frappe.datetime.nowdate(), -30),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.nowdate(),
			reqd: 1,
		},
		{
			fieldname: "department",
			label: __("Department"),
			fieldtype: "Link",
			options: "HD Team",
		},
		{
			fieldname: "tracker",
			label: __("Show"),
			fieldtype: "Select",
			options: "Both\nRevoked\nChild",
			default: "Both",
			reqd: 1,
		},
	],
};
