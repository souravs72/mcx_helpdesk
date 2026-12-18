"""Exercise configurable navigation against a disposable Frappe site."""
import sys
import frappe
from mcx_helpdesk.api.role_hub import get_role_hub, _href
from mcx_helpdesk.setup.navigation import ensure_navigation_defaults


def main(site):
    frappe.init(site=site)
    frappe.connect()
    try:
        frappe.set_user('Administrator')
        assert _href('Desk Page', 'mcx-mis-catalogue') == '/app/mcx-mis-catalogue'
        assert _href('DocType List', 'MCX Problem') == '/app/mcx-problem'
        assert _href('Query Report', 'SLA Compliance') == '/app/query-report/SLA%20Compliance'
        doc = frappe.get_doc('MCX Navigation Item', 'MCX reports')
        doc.label = 'Client reports'
        doc.enabled = 0
        doc.save()
        ensure_navigation_defaults()
        doc.reload()
        assert not doc.enabled and doc.label == 'Client reports'
        items = [item for section in get_role_hub()['sections'] for item in section['items']]
        assert not any(item['label'] == 'Client reports' for item in items)
        doc.enabled = 1
        doc.save()
        items = [item for section in get_role_hub()['sections'] for item in section['items']]
        assert any(item['label'] == 'Client reports' for item in items)
        doc.target_type = 'Desk Page'
        doc.target = '../login'
        try:
            doc.save()
            raise AssertionError('Unsafe target accepted')
        except frappe.ValidationError:
            pass
        frappe.delete_doc('MCX Navigation Item', 'MCX reports')
        ensure_navigation_defaults()
        assert not frappe.db.exists('MCX Navigation Item', 'MCX reports')
        frappe.set_user('Guest')
        try:
            get_role_hub()
            raise AssertionError('Guest navigation access accepted')
        except frappe.PermissionError:
            pass
        print('PASS navigation: route resolution, client edits/deletions survive sync, disabled links hidden, unsafe targets and Guest denied')
    finally:
        frappe.db.rollback()
        frappe.destroy()

if __name__ == '__main__':
    main(sys.argv[1])
