# Copyright (c) 2026, Ascra Technologies LLP and contributors
# For license information, please see license.txt

"""Shared MCX Helpdesk master data and classification rules."""

TEAMS = ["Trading", "Risk", "Clearing", "Logistics", "IT", "Compliance"]
OFFICE_TIERS = ("Front Office", "Middle Office", "Back Office")

# Helpdesk default HD Team records to disable on MCX sites (none by default).
LEGACY_TEAMS: list[str] = []

ISSUE_TYPES = [
	("Trading - Order Entry", "Medium", "Trading"),
	("Trading - Connectivity", "Urgent", "Trading"),
	("Trading - Member Registration", "Medium", "Trading"),
	("Risk - Margin and Limits", "High", "Risk"),
	("Logistics - Warehouse and Delivery", "High", "Logistics"),
	("Trading - Margin Query", "Medium", "Trading"),
	("Clearing - Settlement", "High", "Clearing"),
	("Clearing - Payout", "High", "Clearing"),
	("IT - Portal Access", "High", "IT"),
	("IT - System Downtime", "Urgent", "IT"),
	("Compliance - Reporting", "Medium", "Compliance"),
	("Compliance - KYC", "High", "Compliance"),
]

ISSUE_TYPE_OFFICE_TIERS = {
	"Trading - Order Entry": "Front Office",
	"Trading - Connectivity": "Front Office",
	"Trading - Member Registration": "Front Office",
	"Trading - Margin Query": "Middle Office",
	"Risk - Margin and Limits": "Middle Office",
	"Logistics - Warehouse and Delivery": "Back Office",
}

SUB_ISSUE_TYPES = [
	("Terminal Connectivity", "Trading - Connectivity"),
	("UCC Registration", "Trading - Member Registration"),
	("Margin or Limit Breach", "Risk - Margin and Limits"),
	("Warehouse Receipt Dispute", "Logistics - Warehouse and Delivery"),
	("Order Rejection", "Trading - Order Entry"),
	("Price Mismatch", "Trading - Margin Query"),
	("Settlement Delay", "Clearing - Settlement"),
	("Payout Pending", "Clearing - Payout"),
	("Login Issue", "IT - Portal Access"),
	("Password Reset", "IT - Portal Access"),
	("System Outage", "IT - System Downtime"),
	("Regulatory Filing", "Compliance - Reporting"),
	("KYC Update", "Compliance - KYC"),
]

SUB_ISSUE_TYPE_NAMES = [row[0] for row in SUB_ISSUE_TYPES]
ISSUE_TYPE_NAMES = [row[0] for row in ISSUE_TYPES]

DEMO_AGENTS = [
	{"email": "mcx.risk.agent@example.test", "full_name": "MCX Risk Agent", "team": "Risk"},
	{"email": "mcx.logistics.agent@example.test", "full_name": "MCX Logistics Agent", "team": "Logistics"},
	{"email": "mcx.it.agent@example.test", "full_name": "MCX IT Agent", "team": "IT"},
	{"email": "mcx.trading.agent@example.test", "full_name": "MCX Trading Agent", "team": "Trading"},
	{"email": "mcx.clearing.agent@example.test", "full_name": "MCX Clearing Agent", "team": "Clearing"},
	{"email": "mcx.compliance.agent@example.test", "full_name": "MCX Compliance Agent", "team": "Compliance"},
]

PRIORITY_LADDER = ["Low", "Medium", "High", "Urgent"]
