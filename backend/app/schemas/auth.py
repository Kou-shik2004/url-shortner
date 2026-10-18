# backend/app/schemas/auth.py
# Request and response models for sign-up, login and the signed-in Account.
# The `description` and `example` texts appear in the Swagger page (/docs).
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

# EmailStr only lowercases the domain; the whole address is lowercased so "A@x.com" and "a@x.com"
# are the same Account.
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class Credentials(BaseModel):
    """Sign-up body (JSON)."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"email": "creator@example.com", "password": "correct-horse"}}
    )

    email: Email = Field(description="Email address. Stored in lowercase, so the case is ignored.")
    # At least 8 characters (the NIST minimum). At most 128, because argon2 work grows with the
    # input and a huge password would cost the server a lot of CPU on every sign-up and login.
    password: str = Field(
        min_length=8, max_length=128, description="Password, 8 to 128 characters."
    )


class LoginForm(BaseModel):
    """Login body (form fields). A form, because Swagger's Authorize box posts one."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"username": "creator@example.com", "password": "correct-horse"}
        }
    )

    # The field is called "username" because that is the name of the OAuth2 password flow;
    # it holds the email address.
    username: Annotated[str, AfterValidator(str.lower)] = Field(
        description="The Account's email address (case is ignored)."
    )
    # Same cap as sign-up: no real password is longer, and it stops a huge input from being hashed.
    password: str = Field(max_length=128, description="The Account's password.")


class TokenResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }
    )

    access_token: str = Field(description="JWT valid for 15 minutes. Send it as a Bearer token.")
    token_type: Literal["bearer"] = "bearer"


class AccountResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"email": "creator@example.com", "created_at": "2026-10-18T09:30:00Z"}
        }
    )

    email: str = Field(description="The Account's email address, in lowercase.")
    created_at: datetime = Field(description="When the Account was created.")
