frappe.query_reports["AI Effectiveness"] = {
	formatter(value, row, column, data, default_formatter) {
		// Frappe's Percent formatter otherwise renders an unmeasured rate as 0%.
		if (["rate", "success_count"].includes(column.fieldname) && data?.[column.fieldname] == null) {
			return "—";
		}
		return default_formatter(value, row, column, data);
	},
};
