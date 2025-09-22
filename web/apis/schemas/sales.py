# sales_schemas.py - Validation schemas for sales endpoints
# V_01 - Schema definitions for sales management

from web.apis.models.orders import ORDER_STATUS

# Sales update schema for status changes and updates
sales_update_schema = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["pending", "confirmed", "processing", "shipped", "delivered", "completed", "cancelled", "returned", "refunded"],
            "description": "New status for the sale"
        },
        "delivery_date": {
            "type": ["string", "null"],
            "format": "date",
            "description": "Expected delivery date (YYYY-MM-DD)"
        },
        "delivery_time_slot": {
            "type": ["string", "null"],
            "description": "Time slot for delivery (e.g., '09:00 - 12:00')"
        },
        "tracking_number": {
            "type": ["string", "null"],
            "minLength": 5,
            "maxLength": 100,
            "description": "Shipping tracking number"
        },
        "shipping_method": {
            "type": ["string", "null"],
            "enum": ["standard", "express", "overnight", "pickup"],
            "description": "Shipping method"
        },
        "notes": {
            "type": ["string", "null"],
            "maxLength": 1000,
            "description": "Internal notes about the sale"
        },
        "customer_notification": {
            "type": "boolean",
            "default": True,
            "description": "Whether to notify customer of changes"
        }
    },
    "additionalProperties": False,
    "minProperties": 1
}

# Sales notification schema for customer communications
sales_notification_schema = {
    "type": "object",
    "properties": {
        "notification": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "minLength": 10,
                    "maxLength": 500,
                    "description": "Message to send to customer"
                },
                "type": {
                    "type": "string",
                    "enum": ["status_update", "general", "reminder", "promotional"],
                    "default": "general",
                    "description": "Type of notification"
                },
                "subject": {
                    "type": ["string", "null"],
                    "maxLength": 100,
                    "description": "Email subject line"
                },
                "priority": {
                    "type": "string",
                    "enum": ["low", "normal", "high"],
                    "default": "normal",
                    "description": "Notification priority"
                },
                "send_immediately": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to send notification immediately"
                }
            },
            "required": ["message", "type"],
            "additionalProperties": False
        },
        "timestamp": {
            "type": ["string", "null"],
            "format": "date-time",
            "description": "When the notification was created"
        }
    },
    "required": ["notification"],
    "additionalProperties": False
}

# Sales bulk update schema for batch operations
sales_bulk_update_schema = {
    "type": "object",
    "properties": {
        "sale_ids": {
            "type": "array",
            "items": {
                "type": "integer",
                "minimum": 1
            },
            "minItems": 1,
            "maxItems": 50,
            "uniqueItems": True,
            "description": "Array of sale IDs to update"
        },
        "status": {
            "type": "string",
            "enum": ["pending", "confirmed", "processing", "shipped", "delivered", "completed", "cancelled", "returned", "refunded"],
            "description": "New status to apply to all selected sales"
        },
        "notes": {
            "type": ["string", "null"],
            "maxLength": 500,
            "description": "Notes to add to all selected sales"
        },
        "notify_customers": {
            "type": "boolean",
            "default": False,
            "description": "Whether to notify customers of the status change"
        }
    },
    "required": ["sale_ids", "status"],
    "additionalProperties": False
}

# Sales export schema for data export requests
sales_export_schema = {
    "type": "object",
    "properties": {
        "format": {
            "type": "string",
            "enum": ["csv", "xlsx", "json"],
            "default": "csv",
            "description": "Export file format"
        },
        "timeframe": {
            "type": "string",
            "enum": ["all-time", "today", "yesterday", "this-week", "last-week", "this-month", "last-month", "last-3-months", "this-year"],
            "default": "this-month",
            "description": "Time period to export"
        },
        "status": {
            "type": ["string", "null"],
            "enum": ["pending", "confirmed", "processing", "shipped", "delivered", "completed", "cancelled", "returned", "refunded"],
            "description": "Filter by specific status"
        },
        "include_customer_details": {
            "type": "boolean",
            "default": True,
            "description": "Whether to include customer information"
        },
        "include_product_details": {
            "type": "boolean",
            "default": True,
            "description": "Whether to include detailed product information"
        },
        "fields": {
            "type": ["array", "null"],
            "items": {
                "type": "string",
                "enum": [
                    "id", "tracking_number", "status", "created_at", "updated_at",
                    "total_amount", "subtotal", "tax_amount", "shipping_cost",
                    "customer_name", "customer_email", "customer_phone",
                    "delivery_option", "delivery_date", "delivery_time_slot",
                    "payment_status", "payment_method", "notes"
                ]
            },
            "uniqueItems": True,
            "description": "Specific fields to include in export (null means all fields)"
        }
    },
    "additionalProperties": False
}

# Sales filter schema for advanced filtering
sales_filter_schema = {
    "type": "object",
    "properties": {
        "status": {
            "type": ["string", "array"],
            "items": {
                "type": "string",
                "enum": ["pending", "confirmed", "processing", "shipped", "delivered", "completed", "cancelled", "returned", "refunded"]
            },
            "description": "Filter by status(es)"
        },
        "timeframe": {
            "type": "string",
            "enum": ["all-time", "today", "yesterday", "this-week", "last-week", "this-month", "last-month", "last-3-months", "this-year"],
            "default": "all-time",
            "description": "Time period filter"
        },
        "date_from": {
            "type": ["string", "null"],
            "format": "date",
            "description": "Start date for custom date range (YYYY-MM-DD)"
        },
        "date_to": {
            "type": ["string", "null"],
            "format": "date", 
            "description": "End date for custom date range (YYYY-MM-DD)"
        },
        "customer_email": {
            "type": ["string", "null"],
            "format": "email",
            "description": "Filter by customer email"
        },
        "min_amount": {
            "type": ["number", "null"],
            "minimum": 0,
            "description": "Minimum order amount"
        },
        "max_amount": {
            "type": ["number", "null"],
            "minimum": 0,
            "description": "Maximum order amount"
        },
        "delivery_option": {
            "type": ["string", "null"],
            "enum": ["delivery", "pickup"],
            "description": "Filter by delivery option"
        },
        "payment_status": {
            "type": ["string", "null"],
            "enum": ["pending", "completed", "failed", "refunded"],
            "description": "Filter by payment status"
        },
        "sort_by": {
            "type": "string",
            "enum": ["created_at", "updated_at", "total_amount", "status", "customer_name"],
            "default": "created_at",
            "description": "Field to sort by"
        },
        "sort_order": {
            "type": "string",
            "enum": ["asc", "desc"],
            "default": "desc",
            "description": "Sort order"
        },
        "page": {
            "type": "integer",
            "minimum": 1,
            "default": 1,
            "description": "Page number"
        },
        "page_size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 100,
            "default": 10,
            "description": "Items per page"
        }
    },
    "additionalProperties": False
}

# Sales note schema for adding internal notes
sales_note_schema = {
    "type": "object",
    "properties": {
        "note": {
            "type": "string",
            "minLength": 1,
            "maxLength": 1000,
            "description": "Note content"
        },
        "type": {
            "type": "string",
            "enum": ["general", "customer_service", "fulfillment", "payment", "shipping"],
            "default": "general",
            "description": "Type of note"
        },
        "visibility": {
            "type": "string",
            "enum": ["internal", "customer_visible"],
            "default": "internal",
            "description": "Note visibility level"
        },
        "priority": {
            "type": "string",
            "enum": ["low", "normal", "high"],
            "default": "normal",
            "description": "Note priority"
        }
    },
    "required": ["note"],
    "additionalProperties": False
}

# Sales delivery update schema
sales_delivery_update_schema = {
    "type": "object",
    "properties": {
        "delivery": {
            "type": "object",
            "properties": {
                "deliveryDate": {
                    "type": ["string", "null"],
                    "format": "date",
                    "description": "New delivery date (YYYY-MM-DD)"
                },
                "deliveryTimeSlot": {
                    "type": ["string", "null"],
                    "pattern": "^([0-1]?[0-9]|2[0-3]):[0-5][0-9]\\s*-\\s*([0-1]?[0-9]|2[0-3]):[0-5][0-9]$",
                    "description": "Time slot in format 'HH:MM - HH:MM'"
                },
                "shippingMethod": {
                    "type": ["string", "null"],
                    "enum": ["standard", "express", "overnight", "same-day", "pickup"],
                    "description": "Shipping/delivery method"
                },
                "trackingNumber": {
                    "type": ["string", "null"],
                    "minLength": 5,
                    "maxLength": 100,
                    "description": "Tracking number for shipment"
                },
                "carrier": {
                    "type": ["string", "null"],
                    "maxLength": 50,
                    "description": "Shipping carrier name"
                },
                "estimatedDeliveryTime": {
                    "type": ["string", "null"],
                    "format": "date-time",
                    "description": "Estimated delivery time"
                },
                "specialInstructions": {
                    "type": ["string", "null"],
                    "maxLength": 300,
                    "description": "Special delivery instructions"
                }
            },
            "additionalProperties": False,
            "minProperties": 1
        },
        "updated_at": {
            "type": ["string", "null"],
            "format": "date-time",
            "description": "Update timestamp"
        },
        "notify_customer": {
            "type": "boolean",
            "default": True,
            "description": "Whether to notify customer of delivery update"
        }
    },
    "required": ["delivery"],
    "additionalProperties": False
}