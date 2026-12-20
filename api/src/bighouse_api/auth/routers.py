from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials

from bighouse_api.auth import dependencies, queries, schemas
from bighouse_api.db import get_connection
from bighouse_api.users import queries as user_queries

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=schemas.TokensOut)
async def login(data: schemas.SignIn):
    session = await queries.password_grant(data.email, data.password)
    if session is None:
        raise HTTPException(status_code=401, detail="invalid_credentials")
    return session


@router.post("/refresh", response_model=schemas.TokensOut)
async def refresh(data: schemas.RefreshIn):
    session = await queries.refresh_grant(data.refresh_token)
    if session is None:
        raise HTTPException(status_code=401, detail="invalid_refresh_token")
    return session


@router.post("/logout", status_code=204)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(dependencies.bearer),
):
    if not await queries.logout(credentials.credentials):
        raise HTTPException(status_code=401, detail="invalid_token")
    return Response(status_code=204)


@router.post("/accept-invitation", response_model=schemas.TokensOut)
async def accept_invitation(
    data: schemas.AcceptInvitationIn,
    conn=Depends(get_connection),
):
    session = await queries.verify_token_hash(data.token_hash, "invite")
    if session is None:
        raise HTTPException(status_code=401, detail="invalid_or_expired_link")

    error = await queries.set_password(session["access_token"], data.password)
    if error:
        raise HTTPException(status_code=422, detail=error)

    changes = {"must_change_password": False}
    if data.name is not None:
        changes["name"] = data.name
    await user_queries.update_user(
        conn, user_id=UUID(session["user"]["id"]), changes=changes
    )
    return session


@router.post("/forgot-password", status_code=204)
async def forgot_password(data: schemas.ForgotPasswordIn):
    await queries.send_recovery_email(data.email)
    return Response(status_code=204)


@router.post("/reset-password", response_model=schemas.TokensOut)
async def reset_password(data: schemas.ResetPasswordIn):
    session = await queries.verify_token_hash(data.token_hash, "recovery")
    if session is None:
        raise HTTPException(status_code=401, detail="invalid_or_expired_link")

    error = await queries.set_password(session["access_token"], data.password)
    if error:
        raise HTTPException(status_code=422, detail=error)
    return session