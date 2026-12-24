import asyncio
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from bighouse_api.auth import queries as auth_queries
from bighouse_api.config import settings
from bighouse_api.db import get_connection
from bighouse_api.users import queries as user_queries

ISSUER = f"{settings.supabase_url}/auth/v1"
_jwks = jwt.PyJWKClient(f"{ISSUER}/.well-known/jwks.json")
bearer = HTTPBearer()


def decode_token(token: str) -> dict:
    """Decode a JWT token and return the payload."""
    signing_key = _jwks.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["ES256"],
        audience="authenticated",
        issuer=ISSUER,
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    conn=Depends(get_connection),
) -> dict:
    """Get the current user from the JWT token."""
    try:
        payload = await asyncio.to_thread(decode_token, credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="token_expired") from None
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid_token") from None

    sid = payload.get("session_id")
    if not sid or not await auth_queries.session_exists(conn, UUID(sid)):
        raise HTTPException(status_code=401, detail="session_revoked")

    user = await user_queries.get_user_by_id(conn, user_id=UUID(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=401, detail="invalid_token")
    return user


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Allow only admins. Returns the admin user."""
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="admin_only")
    return user
    