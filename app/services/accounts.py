"""Akun, rumah sakit, dan sesi masuk."""
import secrets
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..core.database import now
from ..core.security import digest, hash_password, new_token, verify_password
from ..models import Hospital, LoginSession, Role, User


class AccountError(ValueError):
    """Pesannya aman ditampilkan ke pengguna."""


def save_hospital(db: Session, name: str, city: str, active: bool = True, hospital: Hospital | None = None) -> Hospital:
    """Buat rumah sakit baru, atau ubah `hospital` bila diberikan."""
    same_name = db.scalar(select(Hospital.id).where(func.lower(Hospital.name) == name.lower()))
    if same_name and (hospital is None or same_name != hospital.id):
        raise AccountError("Nama rumah sakit sudah dipakai.")
    if hospital is None:
        hospital = Hospital(name=name, city=city, active=active)
        db.add(hospital)
    else:
        if not active and not _other_admins(db, Hospital.id != hospital.id):
            raise AccountError("Rumah sakit ini memuat satu-satunya admin yang aktif.")
        hospital.name, hospital.city, hospital.active = name, city, active
        if not active:
            members = select(User.id).where(User.hospital_id == hospital.id)
            db.execute(delete(LoginSession).where(LoginSession.user_id.in_(members)))
    db.flush()
    return hospital


def _other_admins(db: Session, condition) -> int:
    query = select(func.count(User.id)).join(User.hospital)
    return db.scalar(query.where(User.role == Role.ADMIN, User.active, Hospital.active, condition))


def create_user(db: Session, hospital: Hospital, username: str, name: str, password: str, role: Role,
                temporary: bool = False) -> User:
    if db.scalar(select(User.id).where(User.username == username)):
        raise AccountError("Nama pengguna sudah dipakai.")
    user = User(username=username, name=name, password_hash=hash_password(password), role=role, hospital=hospital,
                temporary_password=temporary)
    db.add(user)
    db.flush()
    return user


def update_user(db: Session, user: User, role: Role, active: bool) -> None:
    if (role != Role.ADMIN or not active) and not _other_admins(db, User.id != user.id):
        raise AccountError("Harus ada paling sedikit satu admin yang aktif.")
    user.role, user.active = role, active
    if not active:
        close_sessions(db, user.id)


def temporary_password() -> str:
    return secrets.token_urlsafe(12)


def reset_password(db: Session, user: User) -> str:
    """Ganti dengan kata sandi sementara dan akhiri semua sesinya."""
    password = temporary_password()
    user.password_hash, user.temporary_password = hash_password(password), True
    close_sessions(db, user.id)
    return password


def change_password(db: Session, user: User, old: str, new: str, token: str) -> None:
    if not verify_password(old, user.password_hash):
        raise AccountError("Kata sandi lama salah.")
    if new == old:
        raise AccountError("Kata sandi baru harus berbeda dari yang lama.")
    user.password_hash, user.temporary_password = hash_password(new), False
    close_sessions(db, user.id, keep=token)


def open_session(db: Session, user_id: int, hours: int) -> str:
    db.execute(delete(LoginSession).where(LoginSession.expires_at < now()))
    token = new_token()
    db.add(LoginSession(digest=digest(token), user_id=user_id, expires_at=now() + timedelta(hours=hours)))
    return token


def session_user(db: Session, token: str) -> User | None:
    session = db.get(LoginSession, digest(token))
    if session is None or session.expires_at < now():
        return None
    return session.user if session.user.active and session.user.hospital.active else None


def close_session(db: Session, token: str) -> None:
    db.execute(delete(LoginSession).where(LoginSession.digest == digest(token)))


def close_sessions(db: Session, user_id: int, keep: str | None = None) -> None:
    query = delete(LoginSession).where(LoginSession.user_id == user_id)
    if keep:
        query = query.where(LoginSession.digest != digest(keep))
    db.execute(query)
