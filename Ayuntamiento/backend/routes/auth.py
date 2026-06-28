"""Login endpoint — devuelve JWT."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import Funcionario
from backend.security.auth import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginPayload(BaseModel):
    email: str
    password: str


@router.post("/login", summary="Obtener token JWT")
def login(payload: LoginPayload, db: Session = Depends(get_db)):
    func = db.scalar(select(Funcionario).where(Funcionario.email == payload.email))
    if not func or not verify_password(payload.password, func.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
        )
    token = create_access_token({"sub": str(func.id), "rol": func.rol.value})
    return {"access_token": token, "token_type": "bearer", "nombre": func.nombre, "rol": func.rol.value}
