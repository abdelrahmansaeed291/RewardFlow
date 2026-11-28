from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import current_user, verify_csrf
from app.models import User, Wallet
from app.schemas import AuthRequest, UserOut
from app.security import create_access_token, hash_password, new_csrf_token, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


def set_session(response: Response, user: User, settings: Settings) -> None:
    csrf = new_csrf_token()
    response.set_cookie(
        "access_token",
        create_access_token(user.id, settings),
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        "csrf_cookie",
        csrf,
        max_age=settings.access_token_minutes * 60,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=UserOut, status_code=201)
def register(
    data: AuthRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()
        db.add(Wallet(user_id=user.id, balance=0))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    db.refresh(user)
    set_session(response, user, settings)
    return user


@router.post("/login", response_model=UserOut)
def login(
    data: AuthRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    set_session(response, user, settings)
    return user


@router.post("/logout", status_code=204, dependencies=[Depends(verify_csrf)])
def logout(response: Response) -> None:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("csrf_cookie", path="/")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)) -> User:
    return user
