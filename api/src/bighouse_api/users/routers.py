from fastapi import APIRouter, Depends, HTTPException
from uuid import UUID
from bighouse_api.db import get_connection
from bighouse_api.users import queries
from bighouse_api.users import schemas

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/{user_id}",response_model=schemas.UserOut)
async def get_user(user_id: UUID, conn=Depends(get_connection)):

    user = await queries.get_user_by_id(conn,user_id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail= "user not found")
    return user


@router.get("", response_model=list[schemas.UserOut])
async def get_users(conn=Depends(get_connection)):
    users = await queries.get_users(conn)
    return users