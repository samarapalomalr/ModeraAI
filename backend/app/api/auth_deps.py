"""Dependências HTTP de autenticação (traduz o header Authorization em usuário)."""
from fastapi import Depends, Header, HTTPException

from app.core.dependencies import get_auth_service
from app.core.exceptions import InvalidCredentialsError, InvalidTokenError
from app.services.auth_service import AuthService


def get_current_user(
    authorization: str = Header(default=""),
    service: AuthService = Depends(get_auth_service),
):
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=401,
            detail="Faça login para continuar.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return service.get_current_user(token)
    except (InvalidTokenError, InvalidCredentialsError) as e:
        raise HTTPException(status_code=401, detail=str(e), headers={"WWW-Authenticate": "Bearer"})
