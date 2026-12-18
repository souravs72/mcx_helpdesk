#!/usr/bin/env node
/**
 * Build Helpdesk desk assets with MCX UI overrides (helpdesk source unchanged).
 */
import { execSync } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HELPDESK_DESK = path.resolve(process.env.MCX_HELPDESK_DESK || path.resolve(__dirname, "../../helpdesk/desk"));
const STAGING_DIR = path.join(HELPDESK_DESK, ".mcx-ui-staging");
const VITE_CONFIG = path.resolve(__dirname, "vite.config.cjs");
const DESK_ASSETS = path.resolve(HELPDESK_DESK, "../helpdesk/public/desk/assets");

if (!fs.existsSync(HELPDESK_DESK)) {
	console.error("Helpdesk app not found alongside mcx_helpdesk in bench apps/");
	process.exit(1);
}

if (!fs.existsSync(path.join(HELPDESK_DESK, "node_modules"))) {
	console.log("Installing Helpdesk desk dependencies...");
	execSync("yarn install", { cwd: HELPDESK_DESK, stdio: "inherit" });
}

console.log("Building Helpdesk desk with MCX UI overrides...");
try {
	execSync(`yarn vite build --config "${VITE_CONFIG}"`, {
		cwd: HELPDESK_DESK,
		stdio: "inherit",
	});
	verifyDeskBuild();
	console.log("MCX Helpdesk desk build complete.");
} finally {
	fs.rmSync(STAGING_DIR, { recursive: true, force: true });
	const mcTailwind = path.join(HELPDESK_DESK, "tailwind.mcx.config.js");
	if (fs.existsSync(mcTailwind)) fs.rmSync(mcTailwind);
}

function verifyDeskBuild() {
	const assets = fs.readdirSync(DESK_ASSETS);
	const jsAssets = assets.filter(
		(name) => name.endsWith(".js") && !name.endsWith(".map")
	);
	const jsText = jsAssets
		.map((name) => fs.readFileSync(path.join(DESK_ASSETS, name), "utf8"))
		.join("\n");
	const required = [
		["Child tickets", "child tickets panel"],
		["Live Queue", "supervisor board"],
	];
	for (const [needle, label] of required) {
		if (!jsText.includes(needle)) {
			throw new Error(`MCX desk build verification failed: ${label} not found in desk assets.`);
		}
	}
	console.log("Verified MCX desk build (child tickets, live queue).");
}
