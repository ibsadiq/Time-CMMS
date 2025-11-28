frappe.listview_settings['Location Management'] = {
    add_fields: ["location_type", "status", "customer", "is_group"],
    
    get_indicator: function(doc) {
        const status_colors = {
            "Active": "green",
            "Inactive": "gray",
            "Under Maintenance": "orange",
            "Under Renovation": "blue"
        };
        
        return [__(doc.status), status_colors[doc.status], "status,=," + doc.status];
    },
    
    button: {
        show: function(doc) {
            return doc.location_name;
        },
        get_label: function() {
            return __('View QR Code');
        },
        get_description: function(doc) {
            return __('View/Print QR Code for {0}', [doc.location_name]);
        },
        action: function(doc) {
            frappe.set_route('Form', 'Location Management', doc.name);
        }
    },
    
    onload: function(listview) {
        // Add custom bulk action for QR codes
        listview.page.add_menu_item(__("Print QR Codes"), function() {
            let selected = listview.get_checked_items();
            if (selected.length === 0) {
                frappe.msgprint(__("Please select locations to print QR codes"));
                return;
            }
            
            // Open print dialog with selected locations
            let location_codes = selected.map(d => d.name).join(',');
            window.open(`/api/method/cmms_core.api.print_qr_codes?locations=${location_codes}`, '_blank');
        });
        
        // Add filter for location types
        listview.page.add_inner_button(__("Filter by Type"), function() {
            let d = new frappe.ui.Dialog({
                title: __('Filter by Location Type'),
                fields: [
                    {
                        fieldname: 'location_type',
                        fieldtype: 'Select',
                        label: __('Location Type'),
                        options: ['', 'Property', 'Building', 'Floor', 'Room', 'Common Area', 'Outdoor Area', 'Other']
                    }
                ],
                primary_action_label: __('Apply Filter'),
                primary_action: function(values) {
                    if (values.location_type) {
                        listview.filter_area.add([[listview.doctype, 'location_type', '=', values.location_type]]);
                    }
                    d.hide();
                }
            });
            d.show();
        });
    }
};