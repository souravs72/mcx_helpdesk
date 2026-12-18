frappe.ui.form.on("MCX AI Settings", {
	refresh(frm) {
		if (!frm.perm[0]?.write) return;
		frm.add_custom_button(__("Test provider connection"), () => {
			if (frm.is_dirty()) return frappe.msgprint(__("Save the provider settings first."));
			frappe.call({
				method: "mcx_helpdesk.api.ai.test_provider_connection",
				freeze: true,
				callback: ({message}) => {
					if (message?.connected) frappe.show_alert({message: __("AI provider responded."), indicator: "green"});
				},
			});
		});
	},
});
