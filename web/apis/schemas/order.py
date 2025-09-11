# order_schema = {
#     "$schema": "http://json-schema.org/draft-07/schema#",
#     "type": "object",
#     "properties": {
#         "address_id": {
#             "type": ["integer", "null"]  # Allow null values
#         },
#         "address": {
#             "type": "object",
#             "properties": {
#                 "first_name": {
#                     "type": "string",
#                     "maxLength": 140
#                 },
#                 "last_name": {
#                     "type": "string",
#                     "maxLength": 140
#                 },
#                 "zip_code": {
#                     "type": "string",
#                     "maxLength": 140
#                 },
#                 "street_address": {  # Corrected from "address" to "street_address"
#                     "type": "string",
#                     "maxLength": 140
#                 },
#                 "country": {
#                     "type": "string",
#                     "maxLength": 140
#                 },
#                 "city": {
#                     "type": "string",
#                     "maxLength": 140
#                 }
#             },
#             "required": ["first_name", "last_name", "zip_code", "street_address", "country", "city"]
#         },
#         "cart_items": {
#             "type": "array",
#             "items": {
#                 "type": "object",
#                 "properties": {
#                     "product_id": {  # Changed from "id" to "product_id"
#                         "type": "integer"
#                     },
#                     "quantity": {
#                         "type": "integer",
#                         "minimum": 1
#                     }
#                 },
#                 "required": ["product_id", "quantity"]  # Updated required fields
#             },
#             "minItems": 1
#         }
#     },
#     "anyOf": [
#         { "required": ["cart_items", "address_id"] },  # Requires cart_items and address_id
#         { "required": ["cart_items", "address"] }       # Requires cart_items and address
#     ]
# }


# 
# Updated validation schema to match frontend data structure
# order_schema = {
#     "$schema": "http://json-schema.org/draft-07/schema#",
#     "type": "object",
#     "properties": {
#         "deliveryAddress": {
#             "type": "object",
#             "properties": {
#                 "id": {"type": ["integer", "null"]},
#                 "first_name": {"type": "string", "maxLength": 140},
#                 "last_name": {"type": "string", "maxLength": 140},
#                 "street_address": {"type": "string", "maxLength": 255},
#                 "city": {
#                     "type": "object",
#                     "properties": {
#                         "id": {"type": "integer"},
#                         "name": {"type": "string"}
#                     }
#                 },
#                 "zip_code": {"type": "string", "maxLength": 20},
#                 "phone_number": {"type": "string", "maxLength": 20},
#                 "type": {"type": "string"},
#                 "is_primary": {"type": "boolean"}
#             },
#             "required": ["street_address", "city", "phone_number"]
#         },
#         "deliverySchedule": {
#             "type": ["object", "null"],
#             "properties": {
#                 "date": {"type": "string", "format": "date"},
#                 "timeSlot": {"type": "string"}
#             }
#         },
#         "deliveryOption": {
#             "type": "string",
#             "enum": ["delivery", "pickup"]
#         },
#         "paymentMethod": {
#             "type": "string",
#             "enum": ["paypal", "paystack", "flutterwave", "opay", "pay_on_delivery"]
#         },
#         "items": {
#             "type": "array",
#             "items": {
#                 "type": "object",
#                 "properties": {
#                     "product_id": {"type": "integer"},
#                     "quantity": {"type": "integer", "minimum": 1},
#                     "name": {"type": "string"},
#                     "price": {"type": "number"},
#                     "slug": {"type": "string"}
#                 },
#                 "required": ["product_id", "quantity"]
#             },
#             "minItems": 1
#         },
#         "subtotal": {"type": "number", "minimum": 0},
#         "total": {"type": "number", "minimum": 0},
#         "customerEmail": {"type": "string", "format": "email"},
#         "customerPhone": {"type": ["string", "null"]}
#     },
#     "required": ["deliveryAddress", "deliveryOption", "paymentMethod", "items", "subtotal", "total", "customerEmail"]
# }


# 

# Updated validation schema to match frontend data structure
order_schema = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "delivery_option": {
            "type": "string",
            "enum": ["delivery", "pickup"]
        },
        "address_id": {
            "type": ["integer", "null"]
        },
        "store_id": {
            "type": ["integer", "null"]
        },
        "delivery_date": {
            "type": ["string", "null"],
            "format": "date"
        },
        "delivery_time_slot": {
            "type": ["string", "null"]
        },
        "payment_method": {
            "type": "string",
            "enum": ["paypal", "paystack", "flutterwave", "opay", "pay_on_delivery"]
        },
        "basket_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "integer"},
                    "quantity": {"type": "integer", "minimum": 1}
                },
                "required": ["product_id", "quantity"]
            },
            "minItems": 1
        },
        "customer_email": {
            "type": "string",
            "format": "email"
        },
        "customer_phone": {
            "type": ["string", "null"]
        },
        "subtotal": {
            "type": ["number", "null"]
        },
        "total": {
            "type": ["number", "null"]
        }
    },
    "required": ["delivery_option", "payment_method", "basket_items", "customer_email"],
    "anyOf": [
        {
            # For delivery orders
            "properties": {
                "delivery_option": {"const": "delivery"}
            },
            "required": ["address_id", "delivery_date", "delivery_time_slot"]
        },
        {
            # For pickup orders
            "properties": {
                "delivery_option": {"const": "pickup"}
            },
            "required": ["store_id", "address_id"]  # store_id for pickup location, address_id for store address
        }
    ]
}


# Updated schema for order updates (more restrictive than creation)
order_update_schema = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"]
        },
        "delivery_option": {
            "type": "string",
            "enum": ["delivery", "pickup"]
        },
        "address_id": {
            "type": ["integer", "null"]
        },
        "store_id": {
            "type": ["integer", "null"]
        },
        "delivery_date": {
            "type": ["string", "null"],
            "format": "date"
        },
        "delivery_time_slot": {
            "type": ["string", "null"]
        },
        "payment_method": {
            "type": "string",
            "enum": ["paypal", "paystack", "flutterwave", "opay", "pay_on_delivery"]
        },
        "payment_status": {
            "type": "string",
            "enum": ["pending", "paid", "failed", "refunded"]
        },
        "customer_email": {
            "type": "string",
            "format": "email"
        },
        "customer_phone": {
            "type": ["string", "null"]
        },
        "tracking_number": {
            "type": ["string", "null"]
        },
        "notes": {
            "type": ["string", "null"],
            "maxLength": 500
        }
    },
    "additionalProperties": False  # Don't allow unknown fields
}

