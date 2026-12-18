frappe.query_reports["Daily Agenda and EOD Status"] = {
	filters: [
		{
			fieldname: "agenda_date",
			label: __("Agenda Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
	],
};
