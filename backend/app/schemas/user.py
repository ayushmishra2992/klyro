from pydantic import BaseModel, EmailStr, Field, field_validator

PASSWORD_MIN = 8
PASSWORD_MAX = 128
BCRYPT_MAX_BYTES = 72  # bcrypt ignores everything after 72 bytes


class UserCreate(BaseModel):
    """New registrations. Login is not validated against these rules, so
    existing accounts with shorter passwords keep working."""

    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Name cannot be empty.")
        return value

    @field_validator("password")
    @classmethod
    def _bcrypt_safe(cls, value: str) -> str:
        if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
            raise ValueError(f"Password must be at most {BCRYPT_MAX_BYTES} bytes.")
        if not value.strip():
            raise ValueError("Password cannot be blank.")
        return value


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
