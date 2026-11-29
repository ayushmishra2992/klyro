from bson import ObjectId  # type: ignore
from bson.errors import InvalidId  # type: ignore
from fastapi import HTTPException  # type: ignore


def to_object_id(value: str, label: str = "ID") -> ObjectId:
    """Convert a path/query string into an ObjectId or raise HTTP 400."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=400, detail=f"Invalid {label}.")
