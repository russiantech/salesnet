# from marshmallow import Schema, fields, validate

# class OfferDiscountSchema(Schema):
#     type = fields.Str(required=True, validate=validate.OneOf(['percentage', 'fixed_amount', 'buy_x_get_y']))
#     value = fields.Decimal(required=True, places=2)
#     code = fields.Str()

# class OfferDatesSchema(Schema):
#     start = fields.DateTime(required=True)
#     end = fields.DateTime(required=True)

# class OfferTimeLeftSchema(Schema):
#     days = fields.Int()
#     hours = fields.Int()
#     minutes = fields.Int()
#     seconds = fields.Int()

# class OfferProductSchema(Schema):
#     id = fields.Int()
#     name = fields.Str()
#     price = fields.Decimal(places=2)
#     image = fields.Str()

# class OfferSchema(Schema):
#     id = fields.Int(dump_only=True)
#     title = fields.Str(required=True)
#     slug = fields.Str(dump_only=True)
#     description = fields.Str()
#     discount = fields.Nested(OfferDiscountSchema)
#     is_active = fields.Bool()
#     is_featured = fields.Bool()
#     dates = fields.Nested(OfferDatesSchema)
#     time_left = fields.Nested(OfferTimeLeftSchema, dump_only=True)
#     is_live = fields.Bool(dump_only=True)
#     banner_image = fields.Str()
#     background = fields.Str()
#     text_color = fields.Str()
#     product = fields.Nested(OfferProductSchema)
#     categories = fields.List(fields.Nested("CategorySchema", only=("id", "name")))
#     status = fields.Str(dump_only=True)
#     created_at = fields.DateTime(dump_only=True)
#     updated_at = fields.DateTime(dump_only=True)

# offer_schema = OfferSchema()
# offer_list_schema = OfferSchema(many=True)

# 

# web/apis/schemas/offer.py
from flask import current_app
from jsonschema import validate, ValidationError

# JSON Schema Definitions
OFFER_DISCOUNT_SCHEMA = {
    "type": "object",
    "properties": {
        "type": {
            "type": "string",
            "enum": ["percentage", "fixed_amount", "buy_x_get_y"]
        },
        "value": {
            "type": "number",
            "minimum": 0
        },
        "code": {"type": "string"}
    },
    "required": ["type", "value"]
}

OFFER_DATES_SCHEMA = {
    "type": "object",
    "properties": {
        "start": {"type": "string", "format": "date-time"},
        "end": {"type": "string", "format": "date-time"}
    },
    "required": ["start", "end"]
}

OFFER_TIME_LEFT_SCHEMA = {
    "type": "object",
    "properties": {
        "days": {"type": "integer", "minimum": 0},
        "hours": {"type": "integer", "minimum": 0, "maximum": 23},
        "minutes": {"type": "integer", "minimum": 0, "maximum": 59},
        "seconds": {"type": "integer", "minimum": 0, "maximum": 59}
    }
}

OFFER_PRODUCT_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "price": {"type": "number", "minimum": 0},
        "image": {"type": "string"}
    }
}

OFFER_CATEGORY_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"}
    }
}

OFFER_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "integer"},
        "title": {"type": "string"},
        "slug": {"type": "string"},
        "description": {"type": "string"},
        "discount": {"$ref": "#/definitions/OfferDiscount"},
        "is_active": {"type": "boolean"},
        "is_featured": {"type": "boolean"},
        "dates": {"$ref": "#/definitions/OfferDates"},
        "time_left": {"$ref": "#/definitions/OfferTimeLeft"},
        "is_live": {"type": "boolean"},
        "banner_image": {"type": "string"},
        "background": {"type": "string"},
        "text_color": {"type": "string"},
        "product": {"$ref": "#/definitions/OfferProduct"},
        "categories": {
            "type": "array",
            "items": {"$ref": "#/definitions/OfferCategory"}
        },
        "status": {
            "type": "string",
            "enum": ["draft", "active", "scheduled", "expired"]
        },
        "created_at": {"type": "string", "format": "date-time"},
        "updated_at": {"type": "string", "format": "date-time"}
    },
    "definitions": {
        "OfferDiscount": OFFER_DISCOUNT_SCHEMA,
        "OfferDates": OFFER_DATES_SCHEMA,
        "OfferTimeLeft": OFFER_TIME_LEFT_SCHEMA,
        "OfferProduct": OFFER_PRODUCT_SCHEMA,
        "OfferCategory": OFFER_CATEGORY_SCHEMA
    }
}

OFFER_CREATE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 3},
        "description": {"type": "string"},
        "discount_type": {
            "type": "string",
            "enum": ["percentage", "fixed_amount", "buy_x_get_y"]
        },
        "discount_value": {"type": "number", "minimum": 0},
        "product_ids": {
            "type": "array",
            "items": {"type": "integer"}
        },
        "is_active": {"type": "boolean"},
        "is_featured": {"type": "boolean"},
        "promo_code": {"type": "string"},
        "start_date": {"type": "string", "format": "date-time"},
        "end_date": {"type": "string", "format": "date-time"},
        "banner_image": {"type": "string"},
        "background_gradient": {"type": "string"},
        "text_color": {"type": "string"},
        "category_ids": {
            "type": "array",
            "items": {"type": "integer"}
        }
    },
    "required": ["name", "discount_type", "discount_value", "product_ids"]
}

OFFER_UPDATE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 3},
        "description": {"type": "string"},
        "discount_type": {
            "type": "string",
            "enum": ["percentage", "fixed_amount", "buy_x_get_y"]
        },
        "discount_value": {"type": "number", "minimum": 0},
        "is_active": {"type": "boolean"},
        "is_featured": {"type": "boolean"},
        "promo_code": {"type": "string"},
        "start_date": {"type": "string", "format": "date-time"},
        "end_date": {"type": "string", "format": "date-time"},
        "banner_image": {"type": "string"},
        "background_gradient": {"type": "string"},
        "text_color": {"type": "string"},
        "category_ids": {
            "type": "array",
            "items": {"type": "integer"}
        }
    }
}

# Validation Functions
def validate_offer_create(data):
    try:
        validate(instance=data, schema=OFFER_CREATE_SCHEMA)
        return True, None
    except ValidationError as e:
        current_app.logger.error(f"Offer validation error: {e.message}")
        return False, e.message

def validate_offer_update(data):
    try:
        validate(instance=data, schema=OFFER_UPDATE_SCHEMA)
        return True, None
    except ValidationError as e:
        current_app.logger.error(f"Offer validation error: {e.message}")
        return False, e.message

# Serialization Functions
def serialize_offer(offer):
    """Convert Offer model to JSON-serializable dict"""
    return {
        "id": offer.id,
        "name": offer.name,
        "slug": offer.slug,
        "description": offer.description,
        "discount": {
            "type": offer.discount_type,
            "value": float(offer.discount_value),
            "code": offer.promo_code
        },
        "is_active": offer.is_active,
        "is_featured": offer.is_featured,
        "dates": {
            "start": offer.start_date.isoformat(),
            "end": offer.end_date.isoformat()
        },
        "time_left": offer.time_left,
        "is_live": offer.is_live,
        "banner_image": offer.banner_image,
        "background": offer.background_gradient,
        "text_color": offer.text_color,
        "product": {
            "id": offer.products.id,
            "name": offer.products.name,
            "price": float(offer.products.price),
            "image": offer.products.images[0].file_path if offer.products.images else None
        },
        "categories": [
            {"id": cat.id, "name": cat.name}
            for cat in offer.categories
        ],
        "status": offer.status,
        "created_at": offer.created_at.isoformat(),
        "updated_at": offer.updated_at.isoformat()
    }

def serialize_offer_list(offers):
    """Convert list of Offer models to JSON-serializable list"""
    return [serialize_offer(offer) for offer in offers]