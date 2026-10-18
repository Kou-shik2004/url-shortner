# backend/app/schemas/error.py
# Body of every error the app raises, used to document error responses in Swagger.
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """FastAPI's HTTPException format."""

    detail: str
