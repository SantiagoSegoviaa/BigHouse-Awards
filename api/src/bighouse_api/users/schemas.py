from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=254)
    name: str = Field(min_length=2, max_length=50)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(default=None, min_length=2, max_length=50)
    is_public: bool = None
    tagging_allowed: bool = None
    must_change_password: bool = None


class UserOut(BaseModel):
    id: UUID
    name: str
    role: str
    is_public: bool
    tagging_allowed: bool
    must_change_password: bool
    created_at: datetime
    email: str
    avatar_url: str | None = None


class UsersList(BaseModel):
    count: int
    users: list[UserOut]


class ActiveSessionsOut(BaseModel):
    active_users: int
    emails: list[str]