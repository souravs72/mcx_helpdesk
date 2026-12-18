frappe.ui.form.on("MCX Change Request", {
	refresh(frm) {
		if (frm.is_new() || !frm.perm[0]?.write) return;
		const manager = frappe.user.has_role(["Agent Manager", "System Manager"]);
		function action(label, method, fieldname, decision) {
			frm.add_custom_button(label, () => {
				if (frm.is_dirty()) return frappe.msgprint(__("Save changes before continuing."));
				frappe.prompt(
					{fieldname, fieldtype: "Small Text", label: fieldname === "outcome" ? __("Outcome") : __("Reason"), reqd: 1},
					(values) => frappe.call({
						method: "mcx_helpdesk.mcx_helpdesk.itil." + method,
						args: {change_name: frm.doc.name, ...values, ...(decision ? {decision} : {})},
						freeze: true,
						callback: () => frm.reload_doc(),
					}), label, label
				);
			});
		}
		if (frm.doc.status === "Draft") action(__("Request approval"), "request_change_approval", "reason");
		if (!manager) return;
		if (frm.doc.status === "Pending Approval" && frm.doc.requested_by !== frappe.session.user) {
			action(__("Approve"), "decide_change_request", "decision_reason", "Approved");
			action(__("Reject"), "decide_change_request", "decision_reason", "Rejected");
		}
		if (frm.doc.status === "Approved") action(__("Record implementation"), "complete_change_request", "outcome");
	},
});
