import hmac

from fastapi import Header, HTTPException, status

from app.config import get_settings


def require_internal_token(x_internal_token: str | None = Header(default=None)) -> None:
    configured = get_settings().app_secret
    if configured == "change-me-before-production":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Defina APP_SECRET antes de utilizar a API.",
        )
    if x_internal_token is None or not hmac.compare_digest(x_internal_token, configured):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Não autorizado.")

