from bighouse_api.config import settings

from psycopg_pool import AsyncConnectionPool
from psycopg.rows import dict_row


pool = AsyncConnectionPool(
    settings.database_url,
    open=False,
    kwargs={"row_factory": dict_row}
)

async def get_connection():
    async with pool.connection() as conn:
        yield conn

