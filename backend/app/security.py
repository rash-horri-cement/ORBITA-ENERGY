from functools import lru_cache
from typing import Any
import jwt
from jwt import PyJWKClient
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .config import get_settings

bearer = HTTPBearer(auto_error=False)

@lru_cache
def jwks_client() -> PyJWKClient:
    return PyJWKClient(get_settings().oidc_jwks_url, cache_keys=True)

def extract_scopes(principal: dict[str, Any]) -> set[str]:
    """Normalize OIDC scope claims without treating malformed claims as permissions."""
    raw = principal.get("scope", "")
    if isinstance(raw, str):
        return {item for item in raw.split() if item}
    if isinstance(raw, list) and all(isinstance(item, str) for item in raw):
        return {item for item in raw if item}
    return set()

def current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict[str, Any]:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
    settings = get_settings()
    try:
        signing_key = jwks_client().get_signing_key_from_jwt(credentials.credentials)
        claims = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.oidc_audience,
            issuer=settings.oidc_issuer,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
        return claims
    except Exception as exc:
        # Do not expose token parsing or key-fetch details to callers.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from exc

def require_scope(required_scope: str):
    def dependency(principal: dict[str, Any] = Depends(current_principal)) -> dict[str, Any]:
        if required_scope not in extract_scopes(principal):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient scope")
        return principal
    return dependency
