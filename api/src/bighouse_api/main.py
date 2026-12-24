from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from bighouse_api.users import routers as users_routers
from bighouse_api.auth import routers as auth_routers

from contextlib import asynccontextmanager
from bighouse_api.db import pool
from psycopg_pool import PoolTimeout



@asynccontextmanager
async def lifespan(app: FastAPI):

    try: 
        await pool.open(wait=True, timeout=10)
    except PoolTimeout as e:
        print(f"Error occurred while opening pool: {e}")
    yield
    await pool.close()

app = FastAPI(lifespan=lifespan)
app.include_router(users_routers.router)
app.include_router(auth_routers.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status":"ok"}

# -- simplificar el retorno de errores para tipos no admitidos

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    first_error = exc.errors()[0]
    campo = first_error["loc"][-1]
    return JSONResponse(
        status_code = 422,
        content={"detail": f"Invalid value for '{campo}'"},
    )





