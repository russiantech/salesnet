# schemas/store.py
store_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 3},
        "description": {"type": "string"},
        "phone": {"type": "string"},
        "email": {"type": "string", "format": "email"},
        "manager": {"type": "string"},
        "hours": {"type": "string"},
        "status": {"type": "string", "enum": ["active", "inactive"]},
        "address": {
            "type": "object",
            "properties": {
                "street_address": {"type": "string", "minLength": 5},
                "zip_code": {"type": "string", "minLength": 3},
                "city_id": {"type": "integer"}
            },
            "required": ["street_address", "zip_code", "city_id"]
        }
    },
    "required": ["name", "address"]
}