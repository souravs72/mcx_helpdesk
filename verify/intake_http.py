import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from secrets import token_hex
from socketserver import StreamRequestHandler, ThreadingTCPServer
from threading import Barrier, Thread

import frappe
import requests
from frappe.app import application
from werkzeug.serving import make_server


class LocalMailSink(StreamRequestHandler):
	def handle(self):
		self.wfile.write(b"220 local-test-sink\r\n")
		receiving_message = False
		lines = []
		for line in self.rfile:
			if receiving_message:
				if line == b".\r\n":
					self.server.delivered.append(b"".join(lines))
					self.wfile.write(b"250 queued\r\n")
					receiving_message = False
				else:
					lines.append(line)
				continue

			command = line.split(maxsplit=1)[0].upper()
			if command == b"DATA":
				self.wfile.write(b"354 end with a dot\r\n")
				receiving_message = True
			elif command == b"QUIT":
				self.wfile.write(b"221 bye\r\n")
				return
			else:
				self.wfile.write(b"250 ok\r\n")


site = sys.argv[1]
if site != "mcx-sow-smoke.localhost":
	raise SystemExit("Run this test on the isolated MCX site.")
frappe.init(site=site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
if not frappe.conf.pause_scheduler:
	raise SystemExit("Pause the isolated site's scheduler before checking queued email.")

uid = token_hex(5)
manager = frappe.get_doc(
	doctype="User",
	email=f"manager-{uid}@example.test",
	first_name="Synthetic Intake Operator",
	send_welcome_email=0,
	roles=[{"role": "Agent Manager"}],
	api_key=token_hex(10),
	api_secret=token_hex(16),
).insert()
secret = manager.get_password("api_secret")
frappe.set_user(manager.name)
contact = frappe.get_doc(
	doctype="Contact",
	first_name=f"Smoke Member {uid}",
	email_ids=[{"email_id": f"member-{uid}@example.test", "is_primary": 1}],
).insert()
frappe.set_user("Administrator")
account = frappe.get_doc(
	doctype="Email Account",
	email_account_name=f"Local smoke sink {uid}",
	email_id="sink@example.test",
	enable_outgoing=1,
	default_outgoing=1,
	no_smtp_authentication=1,
	smtp_server="127.0.0.1",
	smtp_port=1,
)
if not frappe.db.exists("Email Account", {"email_id": "sink@example.test", "enable_outgoing": 1}):
	account.db_insert()
frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 1)
frappe.db.set_single_value("HD Settings", "instantly_send_email", 0)
frappe.db.commit()
site_config = Path(site) / "site_config.json"
original_config = site_config.read_bytes()
site_config.write_text(json.dumps(json.loads(original_config) | {"mute_emails": 0}))
frappe.clear_cache()
server = make_server("127.0.0.1", 0, application, threaded=True)
thread = Thread(target=server.serve_forever, daemon=True)
thread.start()
barrier = Barrier(2)


def send(index):
	barrier.wait(timeout=10)
	response = requests.post(
		f"http://127.0.0.1:{server.server_port}/api/method/mcx_helpdesk.api.intake.create_ticket",
		headers={"Host": site, "Authorization": f"token {manager.api_key}:{secret}"},
		json={
			"channel": "API",
			"event_id": f"independent-replay-{uid}",
			"contact": contact.name,
			"subject": f"Parallel request fixture {uid}",
			"message": "This synthetic message exercises replay across independent transactions.",
		},
		timeout=20,
	)
	if response.status_code != 200:
		detail = response.json()
		raise AssertionError(
			(index, response.status_code, detail.get("exception"), detail.get("_server_messages"))
		)
	return response.json()["message"]


try:
	with ThreadPoolExecutor(max_workers=2) as executor:
		first, second = list(executor.map(send, range(2)))
	assert first["ticket"] == second["ticket"], (first, second)
	assert sorted(result["created"] for result in (first, second)) == [False, True]
	frappe.db.rollback()
	assert frappe.db.count("HD Ticket", {"subject": f"Parallel request fixture {uid}"}) == 1
	queue_names = frappe.get_all(
		"Email Queue",
		filters={"reference_doctype": "HD Ticket", "reference_name": first["ticket"]},
		pluck="name",
	)
	assert len(queue_names) == 1, queue_names
	queue = frappe.get_doc("Email Queue", queue_names[0])
	assert queue.status == "Not Sent"
	assert frappe.db.get_value("Email Account", queue.email_account, "smtp_server") == "127.0.0.1"
	frappe.db.set_value("Email Account", queue.email_account, "smtp_port", 1)
	frappe.db.commit()
	frappe.clear_document_cache("Email Account", queue.email_account)
	try:
		queue.send(force_send=True)
	except frappe.ValidationError:
		pass
	else:
		raise AssertionError("An unavailable SMTP service should leave the queued mail retryable.")
	queue.reload()
	assert queue.status == "Not Sent" and queue.retry == 1, (queue.status, queue.retry)
	with ThreadingTCPServer(("127.0.0.1", 0), LocalMailSink) as mail_sink:
		mail_sink.delivered = []
		mail_sink.daemon_threads = True
		mail_thread = Thread(target=mail_sink.serve_forever, daemon=True)
		mail_thread.start()
		try:
			frappe.db.set_value(
				"Email Account", queue.email_account, "smtp_port", mail_sink.server_address[1]
			)
			frappe.db.commit()
			frappe.clear_document_cache("Email Account", queue.email_account)
			queue.send(force_send=True)
			queue.reload()
			assert queue.status == "Sent", queue.status
			assert len(mail_sink.delivered) == 1 and first["ticket"].encode() in mail_sink.delivered[0]
		finally:
			mail_sink.shutdown()
			mail_thread.join(timeout=5)
	print(
		"PASS: concurrent requests committed one ticket and delivered one acknowledgement after SMTP recovery"
	)
finally:
	server.shutdown()
	thread.join(timeout=5)
	site_config.write_bytes(original_config)
	frappe.clear_cache()
	frappe.destroy()
