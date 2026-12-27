"""Pengelolaan rumah sakit, pengguna, dan audit. Semuanya khusus admin."""
from fastapi import APIRouter, HTTPException, Query, Response

from ..models import Hospital, User, record
from ..schemas.account import HospitalData, HospitalOut, NewUser, RowId, TemporaryPassword, UserOut, UserUpdate
from ..services import accounts, audit
from .deps import Admin, Db

router = APIRouter(prefix="/api/manage", tags=["admin"])


def _state(active: bool) -> str:
    return "aktif" if active else "nonaktif"


def _find(db: Db, model, number: int, name: str):
    if (row := db.get(model, number)) is None:
        raise HTTPException(404, f"{name} tidak ditemukan.")
    return row


@router.post("/hospitals", response_model=HospitalOut, status_code=201)
def create_hospital(data: HospitalData, db: Db, admin: Admin):
    try:
        hospital = accounts.save_hospital(db, data.name, data.city, data.active)
    except accounts.AccountError as error:
        raise HTTPException(409, str(error)) from None
    record(db, admin.username, "tambah RS", hospital.name)
    return hospital


@router.put("/hospitals/{hospital_id}", response_model=HospitalOut)
def update_hospital(hospital_id: RowId, data: HospitalData, db: Db, admin: Admin):
    """Menonaktifkan RS mengakhiri sesi semua akunnya dan menghentikan kartu yang ia terbitkan."""
    hospital = _find(db, Hospital, hospital_id, "Rumah sakit")
    try:
        accounts.save_hospital(db, data.name, data.city, data.active, hospital)
    except accounts.AccountError as error:
        raise HTTPException(409, str(error)) from None
    record(db, admin.username, "ubah RS", f"{hospital.name}: {_state(data.active)}")
    return hospital


@router.post("/users", response_model=TemporaryPassword, status_code=201)
def create_user(data: NewUser, db: Db, admin: Admin):
    """Kata sandi sementaranya hanya ada di jawaban ini dan wajib diganti saat pertama masuk."""
    hospital, password = _find(db, Hospital, data.hospital_id, "Rumah sakit"), accounts.temporary_password()
    try:
        user = accounts.create_user(db, hospital, data.username, data.name, password, data.role, temporary=True)
    except accounts.AccountError as error:
        raise HTTPException(409, str(error)) from None
    record(db, admin.username, "tambah pengguna", f"{user.username}: {data.role}, {hospital.name}")
    return {"username": user.username, "password": password}


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: RowId, data: UserUpdate, db: Db, admin: Admin):
    """Menonaktifkan akun mengakhiri sesinya. Admin terakhir tidak bisa diturunkan."""
    user = _find(db, User, user_id, "Pengguna")
    try:
        accounts.update_user(db, user, data.role, data.active)
    except accounts.AccountError as error:
        raise HTTPException(409, str(error)) from None
    record(db, admin.username, "ubah pengguna", f"{user.username}: {data.role}, {_state(data.active)}")
    return user


@router.post("/users/{user_id}/password", response_model=TemporaryPassword)
def reset_password(user_id: RowId, db: Db, admin: Admin):
    """Membuat kata sandi sementara baru dan mengakhiri semua sesi akun itu."""
    user = _find(db, User, user_id, "Pengguna")
    password = accounts.reset_password(db, user)
    record(db, admin.username, "setel ulang sandi", user.username)
    return {"username": user.username, "password": password}


@router.get("/audit.csv", response_class=Response)
def audit_csv(db: Db, _admin: Admin, action: str = Query("", max_length=30)):
    """Paling banyak 5.000 baris terbaru."""
    return Response(audit.to_csv(audit.list_audit(db, action, 5000)), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="audit.csv"'})
