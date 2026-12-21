// Keep the version link and its underlying change record available for inspection.
frappe.ui.form.on("Website Settings", {
	timeline_refresh(frm) {
		if (!frappe.boot.mcx_brand_desk) return;
		$(frm.wrapper).find('.timeline-item a[href*="/version/"] b').each(function () {
			if (["Frappe", "ERPNext"].includes(this.textContent)) {
				this.textContent = __("Default branding");
			}
		});
	},
});
