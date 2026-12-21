frappe.ui.form.on("Navbar Settings", {
	setup(frm) {
		if (!frappe.boot.mcx_brand_desk) return;
		$(frm.wrapper).on("grid-row-render.mcx", (_, row) => {
			const item = row.doc;
			if (item.parentfield !== "help_dropdown" || !item.is_standard ||
				!item.hidden || item.item_label !== "Frappe Support") return;
			row.wrapper.find('[data-fieldname="item_label"] .static-area').text(__("Vendor support"));
			row.wrapper.find('[data-fieldname="route"] .static-area').text(__("External support portal"));
		});
	},
});
