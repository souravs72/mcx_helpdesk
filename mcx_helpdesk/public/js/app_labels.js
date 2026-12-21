frappe.ui.form.on("Installed Applications", {
	setup(frm) {
		if (!frappe.boot.mcx_brand_desk) return;
		$(frm.wrapper).on("grid-row-render.mcx", (_, row) => {
			if (row.doc.parentfield !== "installed_applications") return;
			const name = row.doc.app_name;
			if (name !== "frappe" && name !== "erpnext") return;
			row.wrapper.find('[data-fieldname="app_name"] .static-area')
				.text(name === "frappe" ? __("Core framework") : __("ERP"));
		});
	},
});
