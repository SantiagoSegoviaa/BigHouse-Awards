from pydantic import BaseModel
from uuid import UUID


class UserOut(BaseModel):
    id: UUID
    name: str

