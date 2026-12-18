"""Read-only UI/RPC checks using temporary role-isolated accounts on the named site.

Run from bench/sites with the bench Python. Only verification accounts are created;
existing tickets and client settings are never changed. Accounts are removed afterward.
"""
from __future__ import annotations
import json
import os
import secrets
import sys
from pathlib import Path

import frappe
import requests
from playwright.sync_api import sync_playwright

ROLES = ['Agent', 'Agent Manager', 'Sales User', 'Sales Manager', 'Report Manager', 'System Manager', 'HD Customer', 'HD Customer Manager']


def main(site, base_url, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    accounts = []
    results = []
    frappe.init(site=site)
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        for role in ROLES:
            email = 'mcx-verify-' + secrets.token_hex(6) + '@example.test'
            password = secrets.token_urlsafe(32)
            frappe.get_doc({'doctype': 'User', 'email': email, 'first_name': 'MCX Verification', 'last_name': role,
                'enabled': 1, 'send_welcome_email': 0, 'new_password': password,
                'user_type': 'Website User' if role.startswith('HD Customer') else 'System User',
                'roles': [{'role': role}]}).insert()
            accounts.append((role, email, password))
        frappe.db.commit()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("MCX_BROWSER"), headless=True, args=['--mute-audio'])
            try:
                for role, email, password in accounts:
                    session = requests.Session()
                    login = session.post(base_url+'/api/method/login', data={'usr': email, 'pwd': password}, timeout=30)
                    login.raise_for_status()
                    hub = session.get(base_url+'/api/method/mcx_helpdesk.api.role_hub.get_role_hub', timeout=30)
                    external = role.startswith('HD Customer')
                    if external:
                        assert hub.status_code == 403, (role, hub.status_code)
                    else:
                        assert hub.status_code == 200, (role, hub.status_code, hub.text[:300])
                    data = hub.json().get('message', {}) if not external else {}
                    items = [i for s in data.get('sections', []) for i in s['items']]
                    labels = [i['label'] for i in items]
                    if role == 'Agent':
                        assert 'Lifecycle approvals' not in labels and 'Live Queue' not in labels
                    if role in ['Sales User', 'Sales Manager']:
                        assert 'Sales workspace' in labels and 'Ticket queue' not in labels
                    if role == 'Report Manager':
                        assert 'Report Builder' in labels and 'Ticket queue' not in labels
                    reports = session.get(base_url+'/api/method/mcx_helpdesk.api.reports.get_mis_catalogue', timeout=30)
                    if external or role == 'Report Manager':
                        assert reports.status_code == 403, (role, reports.status_code)
                    else:
                        reports.raise_for_status()
                        ready = [r for r in reports.json()['message'] if r['section']=='mis' and r['available']]
                        print(role, 'reports', [r['sow_no'] for r in ready], flush=True)
                        if role == 'Agent':
                            assert all(r['sow_no'] not in (9, 10) for r in ready)
                        for report in ready:
                            filters = {'from_date': frappe.utils.add_days(frappe.utils.today(), -30), 'to_date': frappe.utils.today(), 'agenda_date': frappe.utils.today()}
                            if report['sow_no'] == 6:
                                filters['customer'] = frappe.db.get_value('HD Customer', {}, 'name')
                            response = session.get(base_url+'/api/method/frappe.desk.query_report.run', params={'report_name': report['name'], 'filters': json.dumps(filters)}, timeout=30)
                            if not response.ok or 'result' not in response.json().get('message', {}):
                                raise AssertionError((role, report['name'], response.status_code, response.json().get('exc_type')))
                    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
                    context.add_cookies([{'name': c.name, 'value': c.value, 'url': base_url} for c in session.cookies])
                    page = context.new_page()
                    failures = []
                    page.on('pageerror', lambda error: failures.append(str(error)))
                    if role in ['Agent', 'Agent Manager']:
                        page.goto(base_url+'/helpdesk/operations', wait_until='domcontentloaded')
                        page.get_by_role('heading', name='Operations', exact=True).wait_for(timeout=30000)
                        page.get_by_role('heading', name='Ticket queue', exact=True).wait_for(timeout=30000)
                        page.screenshot(path=str(output/(role.replace(' ', '-')+'-operations.png')), full_page=True)
                        page.goto(base_url+'/helpdesk/reports', wait_until='domcontentloaded')
                        page.get_by_text('Ticket Volume and Trend', exact=True).wait_for(timeout=30000)
                        page.screenshot(path=str(output/(role.replace(' ', '-')+'-reports.png')), full_page=True)
                        if role == 'Agent':
                            page.set_viewport_size({'width': 390, 'height': 844})
                            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile overflow'
                            page.screenshot(path=str(output/'agent-mobile-reports.png'), full_page=True)
                    elif external:
                        page.goto(base_url+'/helpdesk/operations', wait_until='domcontentloaded')
                        page.wait_for_url(lambda url: '/helpdesk/operations' not in url)
                        assert '/helpdesk/operations' not in page.url, (role, page.url)
                    else:
                        page.goto(base_url+'/app/mcx-role-hub', wait_until='domcontentloaded')
                        page.get_by_text(data['role_label'], exact=True).first.wait_for(timeout=30000)
                        page.screenshot(path=str(output/(role.replace(' ', '-')+'-hub.png')), full_page=True)
                    if role in ['Sales User','Sales Manager']:
                        page.goto(base_url+'/app/mcx-sales-workspace', wait_until='networkidle')
                        page.locator('.mcx-members-content').first.wait_for()
                        print(role, 'workspace', page.locator('.mcx-sales-workspace').inner_text()[:200],flush=True)
                    assert not failures, (role, failures)
                    results.append({'role': role, 'hub_status': hub.status_code, 'links': labels, 'ui': 'passed'})
                    print('PASS', role, 'navigation and frontend', flush=True)
                    context.close()
                    session.get(base_url+'/api/method/logout', timeout=30)
            finally:
                browser.close()
        (output/'results.json').write_text(json.dumps(results, indent=2))
    finally:
        frappe.db.rollback()
        frappe.set_user('Administrator')
        for _, email, _ in accounts:
            for agenda in frappe.get_all('MCX Daily Agenda', filters={'sales_owner': email}, pluck='name'):
                frappe.delete_doc('MCX Daily Agenda', agenda, ignore_permissions=True)
            for name in frappe.get_all('HD Agent', filters={'user': email}, pluck='name'):
                frappe.delete_doc('HD Agent', name, ignore_permissions=True)
            if frappe.db.exists('User', email):
                frappe.delete_doc('User', email, ignore_permissions=True)
        frappe.db.commit()
        frappe.destroy()

if __name__ == '__main__':
    main(*sys.argv[1:])
