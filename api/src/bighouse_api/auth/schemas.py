from pydantic import BaseModel, ConfigDict, Field


class SignIn(BaseModel):
    email: str
    password: str


class TokensOut(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    expires_at: int


class RefreshIn(BaseModel):
    refresh_token: str


class AcceptInvitationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token_hash: str
    password: str = Field(min_length=8, max_length=72)
    name: str = Field(default=None, min_length=2, max_length=50)


class ForgotPasswordIn(BaseModel):
    email: str


class ResetPasswordIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token_hash: str
    password: str = Field(min_length=8, max_length=72)


class ChangePasswordIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str
    new_password: str = Field(min_length=8, max_length=72)