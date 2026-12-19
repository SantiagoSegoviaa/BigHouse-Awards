from psycopg import AsyncConnection, sql
from uuid import UUID

async def get_user_by_id(conn: AsyncConnection, user_id: UUID) -> dict | None:
    current = await conn.execute(
        """
        SELECT U.id, U.name, U.role, U.is_public, U.tagging_allowed, U.must_change_password, U.created_at, U.avatar_key, A.email
        FROM public.users U
        LEFT JOIN auth.users A ON A.id = U.id
        WHERE U.id = %s
        """,
        [user_id]
    )
    return await current.fetchone()


async def get_users(conn: AsyncConnection) -> list[dict]:
    current = await conn.execute(
        """
        SELECT U.id, U.name, U.role, U.is_public, U.tagging_allowed, U.must_change_password, U.created_at, U.avatar_key, A.email
        FROM public.users U
        LEFT JOIN auth.users A ON A.id = U.id
        """ 
    )
    return await current.fetchall()

async def set_avatar_key(conn: AsyncConnection, user_id: UUID, key: str) -> None:
    await conn.execute(
        "update public.users set avatar_key = %s where id = %s",
        [key, user_id],
    )


async def update_user(conn: AsyncConnection, user_id: UUID, changes: dict) -> bool:

    keys = []
    values =[]

    for key, value in changes.items():
        keys.append(sql.SQL("{} = %s").format(sql.Identifier(key)))
        values.append(value)
    values.append(user_id)

    query = sql.SQL("UPDATE public.users SET {} WHERE id = %s")
    sets = sql.SQL(", ").join(keys)
    query = query.format(sets)

    cur = await conn.execute(query, values)
    return cur.rowcount > 0
