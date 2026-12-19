from pydantic import BaseModel


class SignIn(BaseModel):
    email: str
    password: str

class TokensOut(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int