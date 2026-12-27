"""Masuk, keluar, dan ganti kata sandi. Akun hanya dibuat oleh admin."""
from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select

from ..core.security import verify_password
from ..models import User, record
from ..schemas.account import Credentials, PasswordChange, UserOut
from ..services import accounts
from .deps import COOKIE, Db, SignedIn

router = APIRouter(prefix="/api/auth", tags=["akun"])
TOO_MANY = "Terlalu banyak percobaan. Coba lagi 15 menit lagi."


@router.post("/login", response_model=UserOut)
def login(data: Credentials, request: Request, response: Response):
    """Membuka sesi dan memasang cookie."""
    state, address = request.app.state, request.client.host if request.client else "?"
    if not state.address_limiter.take(address) or not state.login_limiter.take(data.username):
        raise HTTPException(429, TOO_MANY)
    with state.sessions() as db:
        user = db.scalar(select(User).where(User.username == data.username))
    # Hash dihitung di luar transaksi, supaya percobaan masuk tidak menahan pekerjaan orang lain.
    valid = verify_password(data.password, user.password_hash if user else None)
    with state.sessions.begin() as db:
        if not valid or not user.active or not user.hospital.active:
            record(db, data.username, "gagal masuk")
            failed = True
        else:
            record(db, user.username, "masuk")
            token, failed = accounts.open_session(db, user.id, state.settings.session_hours), False
    if failed:
        raise HTTPException(401, "Nama pengguna atau kata sandi salah.")
    state.login_limiter.reset(data.username)
    state.address_limiter.give_back(address)
    response.set_cookie(COOKIE, token, max_age=state.settings.session_hours * 3600, httponly=True, samesite="strict",
                        secure=state.settings.cookie_secure)
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Db, _user: SignedIn):
    """Menghapus sesi di server, bukan hanya cookienya."""
    accounts.close_session(db, request.cookies[COOKIE])
    response.delete_cookie(COOKIE, httponly=True, samesite="strict")


@router.get("/me", response_model=UserOut)
def me(user: SignedIn):
    return user


@router.post("/password", status_code=204)
def password(data: PasswordChange, request: Request, db: Db, user: SignedIn):
    """Sesi lain milik akun ini ikut berakhir."""
    limiter, key = request.app.state.login_limiter, f"ganti:{user.id}"
    if not limiter.take(key):
        raise HTTPException(429, TOO_MANY)
    try:
        accounts.change_password(db, user, data.old, data.new, request.cookies[COOKIE])
    except accounts.AccountError as error:
        raise HTTPException(400, str(error)) from None
    limiter.reset(key)
    record(db, user.username, "ganti kata sandi")
