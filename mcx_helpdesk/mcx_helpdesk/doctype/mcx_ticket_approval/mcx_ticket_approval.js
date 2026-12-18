frappe.ui.form.on("MCX Ticket Approval", {
	refresh(frm) {
		if (frm.is_new()) {
			frm.disable_save();
			frm.set_intro(__("Start an approval from the Helpdesk ticket using Close, Revoke, or Reassign."), "blue");
			return;
		}
		if (!frm.doc.__onload?.can_decide || frm.doc.status !== "Pending") return;
		for (const [decision, label] of [["Approved", __("Approve")], ["Rejected", __("Reject")]]) {
			frm.add_custom_button(label, () => frappe.prompt(
				{fieldname: "decision_reason", fieldtype: "Small Text", label: __("Decision reason"), reqd: decision === "Rejected"},
				(values) => frappe.call({
					method: "mcx_helpdesk.api.ticket_status.decide_approval",
					args: {approval_name: frm.doc.name, decision, ...values},
					freeze: true,
					callback: () => frm.reload_doc(),
				}), label, label
			));
		}
	},
});
