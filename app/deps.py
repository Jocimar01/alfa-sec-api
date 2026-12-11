from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import models, security
from app.database import get_db

bearer_scheme = HTTPBearer(description="Cola aqui o access_token devolvido por POST /auth/login.")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    try:
        payload = security.decode_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    username = payload.get("sub")
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user:
        raise HTTPException(status_code=401, detail="Utilizador não encontrado")
    return user


def require_role(*roles: str):
    def _checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requer role em {list(roles)}",
            )
        return user

    return _checker