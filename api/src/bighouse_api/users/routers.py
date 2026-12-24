import asyncio
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from fastapi.security import HTTPAuthorizationCredentials
from PIL import UnidentifiedImageError

from bighouse_api import images, r2
from bighouse_api.auth import queries as auth_queries
from bighouse_api.auth import schemas as auth_schemas
from bighouse_api.auth.dependencies import bearer, get_current_user, require_admin
from bighouse_api.db import get_connection
from bighouse_api.users import queries, schemas

AVATAR_MAX_BYTES = 10 * 1024 * 1024

router = APIRouter(
    prefix="/users",
    tags=["users"],
    dependencies=[Depends(get_current_user)],
)


# ==================================== HELPERS ====================================


def with_avatar_url(user: dict) -> dict:
    key = user.get("avatar_key")
    user["avatar_url"] = r2.sign_get(key) if key else None
    return user


async def apply_update(conn, user_id: UUID, body: schemas.UserUpdate, admin: dict) -> dict:
    changes = body.model_dump(exclude_unset=True, exclude_none=True)

    if not admin and ("must_change_password" in changes or "role" in changes):
        raise HTTPException(status_code=403, detail="admin_only")

    if not changes:
        raise HTTPException(status_code=400, detail="no_changes_provided")

    if not await queries.update_user(conn, user_id=user_id, changes=changes):
        raise HTTPException(status_code=404, detail="user_not_found")

    return with_avatar_url(await queries.get_user_by_id(conn, user_id=user_id))


async def save_avatar(conn, user: dict, file: UploadFile) -> dict:
    data = await file.read(AVATAR_MAX_BYTES + 1)
    if len(data) > AVATAR_MAX_BYTES:
        raise HTTPException(status_code=413, detail="image_too_large")

    try:
        webp = await asyncio.to_thread(images.process_avatar, data)
    except (UnidentifiedImageError, ValueError):
        raise HTTPException(status_code=400, detail="unsupported_image") from None

    key = f"avatars/{user['id']}/{uuid4().hex}.webp"
    await r2.upload(key, webp, "image/webp")
    await queries.set_avatar_key(conn, user_id=user["id"], key=key)

    if user["avatar_key"]:
        await r2.delete(user["avatar_key"])

    user["avatar_key"] = key
    return with_avatar_url(user)


async def remove_avatar(conn, user: dict) -> dict:
    if user["avatar_key"]:
        await r2.delete(user["avatar_key"])
        await queries.set_avatar_key(conn, user_id=user["id"], key=None)

    user["avatar_key"] = None
    return with_avatar_url(user)


async def get_user_or_404(conn, user_id: UUID) -> dict:
    user = await queries.get_user_by_id(conn, user_id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user_not_found")
    return user


# ====================================== ME =======================================


@router.get("/me", response_model=schemas.UserOut)
async def get_me(me: dict = Depends(get_current_user)):
    return with_avatar_url(me)


@router.patch("/me", response_model=schemas.UserOut)
async def update_me(
    body: schemas.UserUpdate,
    me: dict = Depends(get_current_user),
    conn=Depends(get_connection),
):
    return await apply_update(conn, me["id"], body, admin=None)


@router.put("/me/password", status_code=204)
async def change_my_password(
    body: auth_schemas.ChangePasswordIn,
    me: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    check = await auth_queries.password_grant(me["email"], body.current_password)
    if check is None:
        raise HTTPException(status_code=400, detail="wrong_current_password")
    await auth_queries.logout(check["access_token"], scope="local")

    error = await auth_queries.set_password(credentials.credentials, body.new_password)
    if error:
        raise HTTPException(status_code=422, detail=error)
    return Response(status_code=204)


@router.put("/me/avatar", response_model=schemas.UserOut)
async def replace_my_avatar(
    file: UploadFile = File(...),
    me: dict = Depends(get_current_user),
    conn=Depends(get_connection),
):
    return await save_avatar(conn, me, file)


@router.delete("/me/avatar", response_model=schemas.UserOut)
async def delete_my_avatar(
    me: dict = Depends(get_current_user),
    conn=Depends(get_connection),
):
    return await remove_avatar(conn, me)


# ================================ ANY LOGGED USER ================================


@router.get("", response_model=schemas.UsersList)
async def get_users(conn=Depends(get_connection)):
    users = [with_avatar_url(user) for user in await queries.get_users(conn)]
    return {"users": users, "count": len(users)}


# ===================================== ADMIN =====================================


@router.post("", response_model=schemas.UserOut, status_code=201)
async def invite_user(
    body: schemas.UserCreate,
    admin: dict = Depends(require_admin),
    conn=Depends(get_connection),
):
    auth_user = await queries.invite_user(body.email, body.name)
    if auth_user is None:
        raise HTTPException(status_code=409, detail="email_already_registered")

    user = await get_user_or_404(conn, UUID(auth_user["id"]))
    return with_avatar_url(user)


@router.get("/active_users", response_model=schemas.ActiveSessionsOut)
async def get_active_users(
    admin: dict = Depends(require_admin),
    conn=Depends(get_connection),
):
    emails = await queries.get_active_user_emails(conn)
    return {"active_users": len(emails), "emails": emails}


# ================================ ANY LOGGED USER ================================


@router.get("/{user_id}", response_model=schemas.UserOut)
async def get_user(user_id: UUID, conn=Depends(get_connection)):
    return with_avatar_url(await get_user_or_404(conn, user_id))


# ===================================== ADMIN =====================================


@router.patch("/{user_id}", response_model=schemas.UserOut)
async def update_user_admin(
    user_id: UUID,
    body: schemas.UserUpdate,
    admin: dict = Depends(require_admin),
    conn=Depends(get_connection),
):
    return await apply_update(conn, user_id, body, admin)


@router.put("/{user_id}/avatar", response_model=schemas.UserOut)
async def replace_avatar_admin(
    user_id: UUID,
    file: UploadFile = File(...),
    admin: dict = Depends(require_admin),
    conn=Depends(get_connection),
):
    user = await get_user_or_404(conn, user_id)
    return await save_avatar(conn, user, file)


@router.delete("/{user_id}/avatar", response_model=schemas.UserOut)
async def delete_avatar_admin(
    user_id: UUID,
    admin: dict = Depends(require_admin),
    conn=Depends(get_connection),
):
    user = await get_user_or_404(conn, user_id)
    return await remove_avatar(conn, user)


@router.delete("/{user_id}", status_code=204)
async def delete_user_admin(
    user_id: UUID,
    admin: dict = Depends(require_admin),
    conn=Depends(get_connection),
):
    if admin["id"] == user_id:
        raise HTTPException(status_code=400, detail="cannot_delete_yourself")

    user = await get_user_or_404(conn, user_id)
    if user["avatar_key"]:
        await r2.delete(user["avatar_key"])

    if not await queries.delete_user(user_id):
        raise HTTPException(status_code=404, detail="user_not_found")

    return Response(status_code=204)