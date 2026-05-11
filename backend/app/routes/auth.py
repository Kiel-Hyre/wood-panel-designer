from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import create_token, get_current_user
from ..models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class Credentials(BaseModel):
    email: str
    password: str


def _token_response(user: User) -> dict:
    return {"token": create_token(user.id), "user": user.to_dict()}


@router.post("/signup")
def signup(body: Credentials, db: Session = Depends(get_db)):
    email = (body.email or "").strip().lower()
    password = body.password or ""
    if not email or not password:
        raise HTTPException(400, "email and password are required")
    try:
        validate_email(email, check_deliverability=False)
    except EmailNotValidError as e:
        raise HTTPException(400, str(e))
    if len(password) < 8:
        raise HTTPException(400, "password must be at least 8 characters")
    if db.scalar(select(User).filter_by(email=email)):
        raise HTTPException(409, "email already registered")
    user = User(email=email, role="customer")
    user.set_password(password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_response(user)


@router.post("/login")
def login(body: Credentials, db: Session = Depends(get_db)):
    email = (body.email or "").strip().lower()
    user = db.scalar(select(User).filter_by(email=email))
    if not user or not user.check_password(body.password or ""):
        raise HTTPException(401, "invalid credentials")
    return _token_response(user)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": user.to_dict()}
