from uuid import UUID

import httpx
from psycopg import AsyncConnection

from bighouse_api.config import settings

AUTH_URL = f"{settings.supabase_url}/auth/v1"
PUBLIC_HEADERS = {"apikey": settings.supabase_publishable_key}


async def session_exists(conn: AsyncConnection, session_id: UUID) -> bool:
    cur = await conn.execute(
        "SELECT 1 FROM auth.sessions WHERE id = %s",
        [session_id],
    )
    return await cur.fetchone() is not None


async def password_grant(email: str, password: str) -> dict | None:
    """Log in with email and password. None if the credentials are wrong."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AUTH_URL}/token",
            params={"grant_type": "password"},
            headers=PUBLIC_HEADERS,
            json={"email": email, "password": password},
        )
    if response.status_code == 400:
        return None
    response.raise_for_status()
    return response.json()


async def refresh_grant(refresh_token: str) -> dict | None:
    """Exchange a refresh token for new tokens. None if it was rejected."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AUTH_URL}/token",
            params={"grant_type": "refresh_token"},
            headers=PUBLIC_HEADERS,
            json={"refresh_token": refresh_token},
        )
    if response.status_code in (400, 401, 403):
        return None
    response.raise_for_status()
    return response.json()


async def logout(access_token: str, scope: str = "global") -> bool:
    """Close the session(s). False if Supabase rejected the token."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AUTH_URL}/logout",
            params={"scope": scope},
            headers={**PUBLIC_HEADERS, "Authorization": f"Bearer {access_token}"},
        )
    if response.status_code in (401, 403):
        return False
    response.raise_for_status()
    return True


async def verify_token_hash(token_hash: str, link_type: str) -> dict | None:
    """Validate an email link (invite or recovery). Returns a session, or None."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AUTH_URL}/verify",
            headers=PUBLIC_HEADERS,
            json={"type": link_type, "token_hash": token_hash},
        )
    if response.status_code in (400, 401, 403, 404, 422):
        return None
    response.raise_for_status()
    return response.json()


async def set_password(access_token: str, password: str) -> str | None:
    """Set the user's password. None if OK, or Supabase's error code."""
    async with httpx.AsyncClient() as client:
        response = await client.put(
            f"{AUTH_URL}/user",
            headers={**PUBLIC_HEADERS, "Authorization": f"Bearer {access_token}"},
            json={"password": password},
        )
    if response.status_code == 422:
        return response.json().get("error_code", "invalid_password")
    response.raise_for_status()
    return None


async def send_recovery_email(email: str) -> None:
    """Ask Supabase to send the password recovery email."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AUTH_URL}/recover",
            headers=PUBLIC_HEADERS,
            json={"email": email},
        )
    if response.status_code >= 500:
        response.raise_for_status()