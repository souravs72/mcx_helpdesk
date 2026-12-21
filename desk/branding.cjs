// Limit changes to upstream presentation strings. Keep service IDs and API routes intact.
module.exports = function branding(sourceRoot, product = "Helpdesk") {
	const path = require("node:path");
	return {
		name: "mcx-helpdesk-labels",
		enforce: "pre",
		generateBundle: {
			order: "post",
			handler(_, bundle) {
				const manifest = bundle["manifest.webmanifest"];
				if (!manifest || manifest.type !== "asset") return;
				const data = JSON.parse(String(manifest.source));
				data.name = data.short_name = product;
				manifest.source = JSON.stringify(data);
			},
		},
		transformIndexHtml(html) {
			return html.replaceAll("Frappe " + product, product);
		},
		transform(code, id) {
			const file = path.relative(sourceRoot, id).split(path.sep).join("/");
			if (file.endsWith("/ui/src/components/EmailAccounts/services.ts")) {
				return code.replace('label: "Frappe Mail"', 'label: "Mail"')
					.replace("your Frappe Mail account", "your mail account")
					.replace("Frappe Mail site is required", "Mail site is required");
			}
			if (product === "CRM") {
				if (file.startsWith("../") || !/\.(vue|js)$/.test(file)) return null;
				// Translate display copy, never service keys, module imports or DocType names.
				return code.replaceAll("Frappe CRM", "CRM")
					.replace(/__\(\s*(['"])[^'"\n]*?\1/g, text => text.replaceAll("ERPNext", "ERP"))
					.replace("['ERPNext', 'blocks']", "['ERP', 'blocks']")
					.replace("name: 'Frappe Mail',", "name: 'Frappe Mail', label: 'Mail',")
					.replace("Setting up Frappe Mail", "Setting up mail")
					.replace("Frappe Mail Site", "Mail site");
			}
			switch (file) {
				case "components/layouts/Sidebar.vue":
					return code.replaceAll("Frappe Helpdesk", "Helpdesk")
						.replace("Login to Frappe Cloud", "Cloud account");
				case "components/customer/NewCustomerDialog.vue":
					return code.replace('placeholder="Frappe"', 'placeholder="Company name"')
						.replace('placeholder="frappe.io"', 'placeholder="example.com"');
				case "components/Settings/settingsModal.ts":
					return code.replace("Frappe Cloud", "Cloud account")
						.replace(/(component: markRaw\(ERPNextIntegrationSettings\),\s*condition: )\(\) => ([^,]+),/, '$1() => window.apps?.includes("erpnext") && ($2),');
				case "pages/setup/setup.ts":
				case "pages/setup/Setup.vue":
					return code.replaceAll("Frappe Helpdesk", "Helpdesk");
				default:
					return null;
			}
		},
	};
};
