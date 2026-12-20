from uuid import UUID

import httpx
from psycopg import AsyncConnection, sql

from bighouse_api.config import settings

USER_COLUMNS = """
    U.id, U.name, U.role, U.is_public, U.tagging_allowed,
    U.must_change_password, U.created_at, U.avatar_key, A.email
"""


async def get_user_by_id(conn: AsyncConnection, user_id: UUID) -> dict | None:
    cur = await conn.execute(
        f"""
        SELECT {USER_COLUMNS}
        FROM public.users U
        LEFT JOIN auth.users A ON A.id = U.id
        WHERE U.id = %s
        """,
        [user_id],
    )
    return await cur.fetchone()


async def get_users(conn: AsyncConnection) -> list[dict]:
    cur = await conn.execute(
        f"""
        SELECT {USER_COLUMNS}
        FROM public.users U
        LEFT JOIN auth.users A ON A.id = U.id
        """
    )
    return await cur.fetchall()


async def set_avatar_key(conn: AsyncConnection, user_id: UUID, key: str) -> None:
    await conn.execute(
        "UPDATE public.users SET avatar_key = %s WHERE id = %s",
        [key, user_id],
    )


async def update_user(conn: AsyncConnection, user_id: UUID, changes: dict) -> bool:
    keys = []
    values = []
    for key, value in changes.items():
        keys.append(sql.SQL("{} = %s").format(sql.Identifier(key)))
        values.append(value)
    values.append(user_id)

    sets = sql.SQL(", ").join(keys)
    query = sql.SQL("UPDATE public.users SET {} WHERE id = %s").format(sets)
    cur = await conn.execute(query, values)
    return cur.rowcount > 0


async def delete_user(user_id: UUID) -> bool:
    """Delete the user from Supabase Auth. public.users is removed by cascade."""
    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{settings.supabase_url}/auth/v1/admin/users/{user_id}",
            headers={"apikey": settings.supabase_secret_key},
        )

    if response.status_code == 404:
        return False
    response.raise_for_status()
    return True
    
async def get_active_user_emails(conn: AsyncConnection) -> list[str]:
    cur = await conn.execute(
        """
        SELECT DISTINCT A.email
        FROM auth.sessions S
        JOIN auth.users A ON A.id = S.user_id
        ORDER BY A.email
        """
    )
    return [row["email"] for row in await cur.fetchall()]


async def invite_user(email: str, name: str) -> dict | None:
    """Invite a user via Supabase Auth. Returns the auth user, or None if the email exists."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.supabase_url}/auth/v1/invite",
            headers={"apikey": settings.supabase_secret_key},
            json={"email": email, "data": {"name": name}},
        )

    if response.status_code == 422:
        return None
    response.raise_for_status()
    return response.json()
