from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from uuid import UUID, uuid4
from bighouse_api.db import get_connection
from bighouse_api.users import queries
from bighouse_api.users import schemas
from bighouse_api import images, r2

from PIL import UnidentifiedImageError
import asyncio


AVATAR_MAX_BYTES = 10 * 1024 * 1024

router = APIRouter(prefix="/users", tags=["users"])

def with_avatar_url(user: dict) -> dict:
    key = user.get("avatar_key")
    user["avatar_url"] = r2.sign_get(key) if key else None
    return user

@router.put("/{user_id}/avatar", response_model=schemas.UserOut)
async def replace_avatar(
    user_id: UUID, file: UploadFile = File(...), conn=Depends(get_connection)
):
    user = await queries.get_user_by_id(conn, user_id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")

    data = await file.read(AVATAR_MAX_BYTES + 1)
    if len(data) > AVATAR_MAX_BYTES:
        raise HTTPException(status_code=422, detail="image is larger than 10 MB")

    try:
        webp = await asyncio.to_thread(images.process_avatar, data)
    except (UnidentifiedImageError, ValueError):
        raise HTTPException(
            status_code=400, detail="file must be jpg, png, webp or heic"
        ) from None

    key = f"avatars/{user_id}/{uuid4().hex}.webp"
    await r2.upload(key, webp, "image/webp")
    await queries.set_avatar_key(conn, user_id=user_id, key=key)

    old_key = user["avatar_key"]
    if old_key:
        await r2.delete(old_key)

    user["avatar_key"] = key
    return with_avatar_url(user)


@router.delete("/{user_id}/avatar", response_model=schemas.UserOut)
async def delete_user_avatar(user_id: UUID, conn=Depends(get_connection)):
    user = await queries.get_user_by_id(conn, user_id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")

    old_key = user["avatar_key"]
    if old_key:
        await r2.delete(old_key)
        await queries.set_avatar_key(conn, user_id=user_id, key=None)

    user["avatar_key"] = None
    return with_avatar_url(user)

@router.get("/{user_id}",response_model=schemas.UserOut)
async def get_user(user_id: UUID, conn=Depends(get_connection)):
    
    user = await queries.get_user_by_id(conn,user_id=user_id)
    
    if user is None:
        raise HTTPException(status_code=404, detail= "user not found")
    return with_avatar_url(user)


@router.get("", response_model=schemas.UsersList)
async def get_users(conn=Depends(get_connection)):  
    users = await queries.get_users(conn)
    users = [with_avatar_url(user) for user in users]
    return schemas.UsersList(users=users, count=len(users))


@router.patch("/{user_id}", response_model=schemas.UserOut)
async def update_user(user_id: UUID, conn=Depends(get_connection), changes: schemas.UserUpdate = None):
    user = await queries.get_user_by_id(conn, user_id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")
    
    changes = changes.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")
    
    await queries.update_user(conn, user_id=user_id, changes=changes)
    user = await queries.get_user_by_id(conn, user_id=user_id)
    return with_avatar_url(user)
