from fastapi import (
    HTTPException,
    Security,
    status,
)
from fastapi.security import APIKeyHeader
from src.settings.base_settings import settings

API_KEY_NAME = settings.API_KEY_NAME
VALID_API_KEY = settings.API_KEY

header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def verify_api_key(api_key: str = Security(header)):
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Missing {API_KEY_NAME} header",
        )

    if api_key != VALID_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )
