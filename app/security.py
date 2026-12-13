import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from .config import get_settings

basic_scheme = HTTPBasic()
optional_scheme = HTTPBasic(auto_error=False)
settings = get_settings()


def _is_valid(credentials: HTTPBasicCredentials | None) -> bool:
    if credentials is None:
        return False
    valid_user = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        settings.admin_username.encode("utf-8"),
    )
    valid_pass = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        settings.admin_password.encode("utf-8"),
    )
    return valid_user and valid_pass


def require_admin(
    credentials: HTTPBasicCredentials = Depends(basic_scheme),
) -> str:
    """HTTP Basic autentizace pro administrátorské endpointy."""
    if not _is_valid(credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Neplatné přihlašovací údaje",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


def is_admin(
    credentials: HTTPBasicCredentials | None = Depends(optional_scheme),
) -> bool:
    """Volitelná autentizace: vrací True, pokud jsou zaslány platné admin údaje."""
    return _is_valid(credentials)
