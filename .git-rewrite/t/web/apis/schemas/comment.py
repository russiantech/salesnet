
# Update comment_schema in schemas/comment.py
comment_schema = {
    "type": "object",
    "properties": {
        "content": {"type": "string", "minLength": 50, "maxLength": 1000},
        "rating": {"type": "integer", "minimum": 1, "maximum": 5},
        "recommend": {"type": "boolean"}
    },
    "required": ["content", "rating"]
}

comment_schema_01 = {
    "type": "object",
    "properties": {
        "content": {"type": "string", "minLength": 1},  # Ensure content is a non-empty string
        "rating": {"type": "number"},  # Ensure rating is a number
    },
    "anyOf": [  # At least one of content or rating must be provided
        {"required": ["content"]},
        {"required": ["rating"]}
    ],
    "additionalProperties": False  # Disallow extra properties
}
