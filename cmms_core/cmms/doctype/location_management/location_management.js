// Copyright (c) 2025, Abubakar Ibrahim and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Location Management", {
// 	refresh(frm) {

// 	},
// });
frappe.ui.form.on('Location Management', {
    refresh: function(frm) {
        // Add custom buttons
        if (!frm.is_new()) {
            // View QR Code button
            frm.add_custom_button(__('View QR Code'), function() {
                show_qr_code_dialog(frm);
            }, __('Actions'));
            
            // Print QR Code button
            frm.add_custom_button(__('Print QR Code'), function() {
                print_qr_code(frm);
            }, __('Actions'));
            
            // View on Map (if GPS coordinates available)
            if (frm.doc.primary_address) {
                frm.add_custom_button(__('View on Map'), function() {
                    open_location_map(frm);
                }, __('Actions'));
            }
        }
        
        // Set queries for link fields
        frm.set_query('parent_location_management', function() {
            return {
                filters: {
                    'is_group': 1,
                    'name': ['!=', frm.doc.name]  // Prevent self-reference
                }
            };
        });
        
        frm.set_query('customer', function() {
            return {
                filters: {
                    'disabled': 0
                }
            };
        });
        
        frm.set_query('primary_address', function() {
            if (frm.doc.customer) {
                return {
                    filters: {
                        'link_doctype': 'Customer',
                        'link_name': frm.doc.customer
                    }
                };
            }
        });
    },
    
    location_type: function(frm) {
        // Auto-set is_group based on location type
        if (frm.doc.location_type in ['Property', 'Building', 'Floor']) {
            frm.set_value('is_group', 1);
        } else if (frm.doc.location_type in ['Room', 'Outdoor Area']) {
            frm.set_value('is_group', 0);
        }
    },
    
    parent_location_management: function(frm) {
        // Inherit customer from parent if not set
        if (frm.doc.parent_location_management && !frm.doc.customer) {
            frappe.db.get_value('Location Management', 
                frm.doc.parent_location_management, 
                'customer', 
                function(r) {
                    if (r && r.customer) {
                        frm.set_value('customer', r.customer);
                    }
                }
            );
        }
    },
    
    customer: function(frm) {
        // Load customer's addresses
        if (frm.doc.customer && frm.doc.location_type === 'Property') {
            frappe.call({
                method: 'frappe.contacts.doctype.address.address.get_address_display',
                args: {
                    'address_dict': {
                        'link_doctype': 'Customer',
                        'link_name': frm.doc.customer
                    }
                },
                callback: function(r) {
                    if (r.message) {
                        frm.set_query('primary_address', function() {
                            return {
                                filters: {
                                    'link_doctype': 'Customer',
                                    'link_name': frm.doc.customer
                                }
                            };
                        });
                    }
                }
            });
        }
    }
});

// Helper functions
function show_qr_code_dialog(frm) {
    if (!frm.doc.qr_code_image) {
        frappe.msgprint(__('QR Code not generated yet. Please save the document.'));
        return;
    }
    
    let d = new frappe.ui.Dialog({
        title: __('QR Code for {0}', [frm.doc.location_name]),
        fields: [
            {
                fieldtype: 'HTML',
                fieldname: 'qr_code_html'
            }
        ]
    });
    
    d.fields_dict.qr_code_html.$wrapper.html(`
        <div style="text-align: center; padding: 20px;">
            <img src="${frm.doc.qr_code_image}" style="max-width: 300px;" />
            <p style="margin-top: 15px; font-weight: bold;">${frm.doc.location_code}</p>
            <p>${frm.doc.location_name}</p>
        </div>
    `);
    
    d.show();
}

function print_qr_code(frm) {
    if (!frm.doc.qr_code_image) {
        frappe.msgprint(__('QR Code not generated yet. Please save the document.'));
        return;
    }
    
    let print_window = window.open('', '_blank');
    print_window.document.write(`
        <html>
            <head>
                <title>QR Code - ${frm.doc.location_name}</title>
                <style>
                    body {
                        font-family: Arial, sans-serif;
                        text-align: center;
                        padding: 20px;
                    }
                    img {
                        max-width: 400px;
                        margin: 20px auto;
                        display: block;
                    }
                    h2 { margin: 10px 0; }
                    p { margin: 5px 0; }
                    @media print {
                        button { display: none; }
                    }
                </style>
            </head>
            <body>
                <h2>${frm.doc.location_name}</h2>
                <p><strong>Code:</strong> ${frm.doc.location_code}</p>
                <p><strong>Type:</strong> ${frm.doc.location_type}</p>
                <img src="${frm.doc.qr_code_image}" />
                <button onclick="window.print()">Print</button>
            </body>
        </html>
    `);
}

function open_location_map(frm) {
    frappe.call({
        method: 'frappe.contacts.doctype.address.address.get_address_display',
        args: {
            'address_doc': frm.doc.primary_address
        },
        callback: function(r) {
            if (r.message) {
                // Open Google Maps with address
                let address = encodeURIComponent(r.message);
                window.open(`https://www.google.com/maps/search/?api=1&query=${address}`, '_blank');
            }
        }
    });
}