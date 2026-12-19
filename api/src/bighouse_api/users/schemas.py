from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from datetime import datetime


class UserAvatarOut(BaseModel):
    upload_url: str
    file_key: str


class UserAvatarIn(BaseModel):
    content_type: str


class UserUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")
    name: str = Field(default=None, min_length=2, max_length=50)
    is_public: bool | None = None
    tagging_allowed: bool | None = None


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