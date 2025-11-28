import frappe
from frappe.utils import now_datetime

def set_request_fields(doc, method):
    # If user did not manually set these fields
    if not doc.requested_by:
        doc.requested_by = frappe.session.user

    if not doc.requested_on:
        doc.requested_on = now_datetime()
