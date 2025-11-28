import frappe

def set_work_order_id(doc, method):
    # Auto generate WO ID: WO-YYYYMMDD-#### 
    date_str = frappe.utils.nowdate().replace("-", "")
    last = frappe.db.sql("""SELECT name FROM `tabWork Order` 
                            WHERE name LIKE %s ORDER BY creation DESC LIMIT 1""", 
                            ("WO-"+date_str+"-%",))
    if last:
        last_num = int(last[0][0].split("-")[-1])
        doc.work_order_id = f"WO-{date_str}-{last_num+1:04d}"
    else:
        doc.work_order_id = f"WO-{date_str}-0001"


def update_asset_status(doc, method):
    asset = frappe.get_doc("Asset", doc.asset)
    if doc.status == "In Progress":
        asset.status = "Down"
        asset.db_update()
    elif doc.status == "Completed":
        asset.status = "Operational"
        # Create Downtime Log automatically
        frappe.get_doc({
            "doctype": "Downtime Log",
            "asset": doc.asset,
            "downtime_start": doc.actual_start,
            "downtime_end": doc.actual_end,
            "work_order": doc.name
        }).insert()
