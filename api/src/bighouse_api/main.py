from fastapi import FastAPI
from bighouse_api.users import routers as users_routers

from contextlib import asynccontextmanager
from bighouse_api.db import pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    await pool.open(wait=True, timeout=10)
    yield
    await pool.close()


app = FastAPI(lifespan=lifespan)
app.include_router(users_routers.router)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status":"ok"}




