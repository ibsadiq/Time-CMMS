# Copyright (c) 2025, Abubakar Ibrahim and contributors
# For license information, please see license.txt

# import frappe
# -*- coding: utf-8 -*-
# Copyright (c) 2024, [Your Company] and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils.nestedset import NestedSet
import qrcode
import io
import base64

class LocationManagement(NestedSet):
    # Frappe will use auto-generated 'parent_location_management'
    
    def autoname(self):
        """Generate location_code automatically"""
        if not self.location_code:
            self.location_code = self.generate_location_code()
        self.name = self.location_code
    
    def validate(self):
        """Validation logic"""
        self.validate_property_address()
        self.validate_hierarchy()
        self.inherit_from_parent()
        
    def on_update(self):
        """After save actions"""
        self.generate_qr_code()
    
    def validate_property_address(self):
        """Property level must have address"""
        if self.location_type == "Property" and not self.primary_address:
            frappe.throw(_("Property must have a Primary Address"))
    
    def validate_hierarchy(self):
        """Validate tree structure rules"""
        if not self.is_group:
            # Check if it has children
            children = frappe.get_all("Location Management", 
                                     filters={"parent_location_management": self.name})
            if children:
                frappe.throw(_("Cannot mark as non-group. This location has child locations."))
    
    def inherit_from_parent(self):
        """Inherit fields from parent if not set"""
        if self.parent_location_management:
            parent = frappe.get_cached_doc("Location Management", self.parent_location_management)
            
            # Inherit customer if not set
            if not self.customer and parent.customer:
                self.customer = parent.customer
            
            # Inherit property_manager if not set
            if not self.property_manager and parent.property_manager:
                self.property_manager = parent.property_manager
            
            # Inherit cost_center if not set
            if not self.cost_center and parent.cost_center:
                self.cost_center = parent.cost_center
    
    def generate_location_code(self):
        """Generate unique location code"""
        # Get abbreviation based on type
        type_abbr = {
            "Property": "PROP",
            "Building": "BLD",
            "Floor": "FL",
            "Room": "RM",
            "Common Area": "CA",
            "Outdoor Area": "OA",
            "Other": "OTH"
        }.get(self.location_type, "LOC")
        
        # Build hierarchical code
        if self.parent_location_management:
            parent = frappe.get_cached_doc("Location Management", self.parent_location_management)
            parent_code = parent.location_code
            
            # Count siblings of same type
            siblings = frappe.get_all("Location Management", 
                                     filters={
                                         "parent_location_management": self.parent_location_management,
                                         "location_type": self.location_type
                                     })
            sequence = len(siblings) + 1
            
            # Format based on type
            if self.location_type == "Floor" and self.floor_number:
                code = f"{parent_code}-{type_abbr}-{str(self.floor_number).zfill(2)}"
            elif self.location_type == "Room" and self.room_number:
                code = f"{parent_code}-{self.room_number}"
            else:
                code = f"{parent_code}-{type_abbr}-{str(sequence).zfill(3)}"
        else:
            # Root level - Property
            count = frappe.db.count("Location Management", {"location_type": "Property"})
            code = f"{type_abbr}-{str(count + 1).zfill(3)}"
        
        return code
    
    def generate_qr_code(self):
        """Generate QR code for this location"""
        # Prepare QR data
        qr_data = {
            "location_code": self.location_code,
            "location_name": self.location_name,
            "location_type": self.location_type,
            "url": frappe.utils.get_url() + f"/app/location-management/{self.name}"
        }
        
        self.qr_code_data = frappe.as_json(qr_data)
        
        # Generate QR code image
        qr = qrcode.QRCode(version=1, box_size=10, border=2)
        qr.add_data(self.qr_code_data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        # Save as file
        file_name = f"qr_code_{self.location_code}.png"
        
        # Check if file already exists
        existing_file = frappe.db.get_value("File", {
            "attached_to_doctype": "Location Management",
            "attached_to_name": self.name,
            "file_name": file_name
        })
        
        if existing_file:
            # Update existing file
            file_doc = frappe.get_doc("File", existing_file)
            file_doc.content = img_str
            file_doc.save(ignore_permissions=True)
        else:
            # Create new file
            file_doc = frappe.get_doc({
                "doctype": "File",
                "file_name": file_name,
                "attached_to_doctype": "Location Management",
                "attached_to_name": self.name,
                "content": img_str,
                "decode": True
            })
            file_doc.save(ignore_permissions=True)
        
        self.db_set("qr_code_image", file_doc.file_url, update_modified=False)


# Whitelisted API methods for frontend consumption

@frappe.whitelist()
def get_location_tree(parent=None):
    """Get location hierarchy tree"""
    filters = {}
    if parent:
        filters["parent_location_management"] = parent
    else:
        filters["parent_location_management"] = ["is", "not set"]
    
    locations = frappe.get_all(
        "Location Management",
        filters=filters,
        fields=["name", "location_name", "location_type", "location_code", 
                "is_group", "status", "parent_location_management"],
        order_by="location_name"
    )
    
    return locations


@frappe.whitelist()
def get_location_details(location_code):
    """Get full details of a location"""
    location = frappe.get_doc("Location Management", location_code)
    
    return {
        "name": location.name,
        "location_name": location.location_name,
        "location_code": location.location_code,
        "location_type": location.location_type,
        "status": location.status,
        "customer": location.customer,
        "property_manager": location.property_manager,
        "primary_address": location.primary_address,
        "access_instructions": location.access_instructions,
        "qr_code_data": location.qr_code_data,
        "qr_code_image": location.qr_code_image,
        "contacts": location.location_contacts,
        "attributes": location.location_attributes,
        "parent": location.parent_location_management
    }


@frappe.whitelist()
def get_locations_by_customer(customer):
    """Get all locations for a specific customer"""
    locations = frappe.get_all(
        "Location Management",
        filters={"customer": customer, "disabled": 0},
        fields=["name", "location_name", "location_type", "location_code", 
                "status", "parent_location_management"],
        order_by="location_name"
    )
    
    return locations


@frappe.whitelist()
def scan_qr_code(qr_data):
    """Process scanned QR code and return location details"""
    import json
    
    try:
        data = json.loads(qr_data)
        location_code = data.get("location_code")
        
        if not location_code:
            frappe.throw(_("Invalid QR Code"))
        
        return get_location_details(location_code)
    
    except json.JSONDecodeError:
        frappe.throw(_("Invalid QR Code format"))


@frappe.whitelist()
def get_child_locations(parent_location):
    """Get immediate children of a location"""
    children = frappe.get_all(
        "Location Management",
        filters={"parent_location_management": parent_location, "disabled": 0},
        fields=["name", "location_name", "location_type", "location_code", 
                "is_group", "status"],
        order_by="location_name"
    )
    
    return children


@frappe.whitelist()
def update_location_status(location_code, new_status):
    """Update location status"""
    allowed_statuses = ["Active", "Inactive", "Under Maintenance", "Under Renovation"]
    
    if new_status not in allowed_statuses:
        frappe.throw(_("Invalid status"))
    
    location = frappe.get_doc("Location Management", location_code)
    location.status = new_status
    location.save(ignore_permissions=True)
    
    return {"success": True, "message": _("Status updated successfully")}