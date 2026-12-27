"""Ketergantungan bersama: basis data dan pengguna yang sedang masuk."""
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..models import Role, User
from ..services.accounts import session_user

COOKIE = "eco_session"


class PasswordChangeNeeded(HTTPException):
    pass


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessions() as db:
        yield db
        db.commit()  # tidak tercapai bila ada kesalahan, jadi perubahannya batal


# scope="function": perubahan disimpan sebelum jawaban dikirim, jadi permintaan berikutnya melihatnya.
Db = Annotated[Session, Depends(get_db, scope="function")]


def signed_in(request: Request, db: Db) -> User:
    user = session_user(db, request.cookies.get(COOKIE, ""))
    if user is None:
        raise HTTPException(401, "Silakan masuk dulu.")
    return user


# Hanya untuk halaman akun: pemakai kata sandi sementara harus bisa membukanya untuk mengganti kata sandi.
SignedIn = Annotated[User, Depends(signed_in)]


def current_user(user: SignedIn) -> User:
    if user.temporary_password:
        raise PasswordChangeNeeded(403, "Ganti kata sandi sementara Anda dulu di halaman Akun.")
    return user


def _only(*roles: Role):
    def check(user: Annotated[User, Depends(current_user)]) -> User:
        if user.role not in roles:
            raise HTTPException(403, f"Bagian ini khusus {' dan '.join(roles)}.")
        return user
    return check


CurrentUser = Annotated[User, Depends(current_user)]
Officer = Annotated[User, Depends(_only(Role.OFFICER))]
Doctor = Annotated[User, Depends(_only(Role.DOCTOR))]
Staff = Annotated[User, Depends(_only(Role.OFFICER, Role.DOCTOR))]
Admin = Annotated[User, Depends(_only(Role.ADMIN))]
