// Run the installed CRM build with its own Vite version and MCX presentation plugin.
import { createRequire } from "node:module";
import { copyFileSync } from "node:fs";
import path from "node:path";
import branding from "./branding.cjs";

const root = path.resolve(import.meta.dirname, "../../crm/frontend");
const requireCRM = createRequire(path.join(root, "package.json"));
const { build } = await import(requireCRM.resolve("vite"));
process.chdir(root);
await build({
	base: "/assets/crm/frontend/",
	plugins: [branding(path.join(root, "src"), "CRM")],
});
copyFileSync("../crm/public/frontend/index.html", "../crm/www/crm.html");
