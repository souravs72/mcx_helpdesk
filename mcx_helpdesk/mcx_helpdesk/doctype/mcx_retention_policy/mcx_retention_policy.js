frappe.ui.form.on("MCX Retention Policy", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.enabled || !frm.perm[0]?.write) return;
		frm.add_custom_button(__("Queue archive run"), () => {
			if (frm.is_dirty()) return frappe.msgprint(__("Save the policy changes first."));
			frappe.call({
				method: "mcx_helpdesk.mcx_helpdesk.governance.queue_policy",
				args: {policy_name: frm.doc.name},
				freeze: true,
				callback: ({message}) => {
					if (message?.queued) frappe.show_alert({message: __("Archive run queued."), indicator: "green"});
				},
			});
		});
	},
});
