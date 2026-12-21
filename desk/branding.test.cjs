const test = require("node:test");
const assert = require("node:assert/strict");
const branding = require("./branding.cjs");

test("only changes intended UI labels and retains service identifiers", () => {
	const crm = branding("/src", "CRM");
	const code = "const t = __('Connect ERPNext to Frappe CRM'); const dt = 'ERPNext CRM Settings';";
	assert.equal(crm.transform(code, "/src/components/Settings/ERPNextSettings.vue"),
		"const t = __('Connect ERP to CRM'); const dt = 'ERPNext CRM Settings';");
	assert.equal(crm.transform('service: "Frappe Mail", label: "Frappe Mail"', "/ui/src/components/EmailAccounts/services.ts"),
		'service: "Frappe Mail", label: "Mail"');
	assert.equal(branding("/src").transform("Frappe", "/src/other.vue"), null);
});

test("keeps application launch paths unchanged", () => {
	const file = { type: "asset", source: '{"name":"Frappe Helpdesk","start_url":"/helpdesk"}' };
	branding("/src").generateBundle.handler({}, { "manifest.webmanifest": file });
	assert.deepEqual(JSON.parse(file.source), {name:"Helpdesk", short_name:"Helpdesk", start_url:"/helpdesk"});
});
