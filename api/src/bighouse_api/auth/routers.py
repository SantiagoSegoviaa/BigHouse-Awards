import httpx
from fastapi import APIRouter, HTTPException

from bighouse_api.auth import schemas
from bighouse_api.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=schemas.TokensOut)
async def login(data: schemas.SignIn):

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.supabase_url}/auth/v1/token",
            params={"grant_type": "password"},
            headers={"apikey": settings.supabase_publishable_key},
            json={"email": data.email, "password": data.password}
        )

        if response.status_code == 400:
            raise HTTPException(status_code=400, detail="Invalid email or password")

        response.raise_for_status()
        return response.json()