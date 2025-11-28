import frappe

def set_auto_fields(doc, method):
    if not doc.uploaded_by:
        doc.uploaded_by = frappe.session.user
    if not doc.uploaded_on:
        doc.uploaded_on = frappe.utils.now_datetime()
