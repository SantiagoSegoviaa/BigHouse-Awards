from bighouse_api.db import get_connection
from psycopg import AsyncConnection 
from uuid import UUID

async def get_user_by_id(conn: AsyncConnection, user_id: UUID, Depends=(get_connection)) -> dict | None:
    current = await conn.execute(
        "select id, name from public.users where id = %s",
        [user_id]
    )
    return await current.fetchone()


async def get_users(conn: AsyncConnection, Depends=(get_connection)) -> list[dict]:
    current = await conn.execute(
        "select id, name from public.users"
    )
    return await current.fetchall()
