
# Update reviews_schema in schemas/reviews.py
reviews_schema = {
    "type": "object",
    "properties": {
        "comment": {"type": "string", "minLength": 10, "maxLength": 1000},
        "rating": {"type": "integer", "minimum": 1, "maximum": 5},
        "recommend": {"type": "boolean"}
    },
    "required": ["comment", "rating"]
}

reviews_schema_01 = {
    "type": "object",
    "properties": {
        "comment": {"type": "string", "minLength": 1},  # Ensure comment is a non-empty string
        "rating": {"type": "number"},  # Ensure rating is a number
    },
    "anyOf": [  # At least one of comment or rating must be provided
        {"required": ["comment"]},
        {"required": ["rating"]}
    ],
    "additionalProperties": False  # Disallow extra properties
}
