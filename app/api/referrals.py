"""Pemeriksaan RS lain yang dibuka lewat kode kartu pasien."""
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from ..models import Referral, record
from ..schemas.account import RowId
from ..schemas.exam import Code, MarkersOut, ReferralDetail, ReferralOut
from ..services import consents, exams, viewing
from .deps import Db, Staff

router = APIRouter(prefix="/api/referrals", tags=["rujukan"])
REFUSED = "Kode tidak dikenal atau sudah tidak berlaku."
ENDED = "Persetujuan pasien untuk rujukan ini sudah dicabut atau berakhir."


def open_referral(db: Db, user: Staff, referral_id: RowId, action: str) -> Referral:
    """Satu-satunya pintu ke data RS lain: persetujuan diperiksa dan aksesnya dicatat setiap kali."""
    referral = consents.find_referral(db, user, referral_id)
    if referral is None:
        raise HTTPException(404, "Rujukan tidak ditemukan.")
    if not referral.consent.usable:
        raise HTTPException(410, ENDED)
    exams.log_access(db, user, referral.consent.exam, action, referral.consent)
    return referral


def summary(referral: Referral) -> dict:
    consent = referral.consent
    return {"id": referral.id, "opened_at": referral.opened_at, "expires_at": consent.expires_at,
            "status": "berlaku" if consent.usable else "berakhir"}


@router.post("", response_model=ReferralOut, status_code=201)
def redeem(data: Code, request: Request, db: Db, user: Staff):
    """Menukar kode kartu dengan rujukan. Dibatasi 10 kali salah per orang dan 40 per RS dalam 15 menit."""
    limiters = ((request.app.state.code_limiter, f"orang:{user.id}"),
                (request.app.state.hospital_code_limiter, f"rs:{user.hospital_id}"))
    if not all(limiter.take(key) for limiter, key in limiters):
        raise HTTPException(429, "Terlalu banyak kode yang dicoba. Coba lagi 15 menit lagi.")
    try:
        referral = consents.redeem(db, user, data.code)
    except consents.ConsentError as error:
        raise HTTPException(409, str(error)) from None
    if referral is None:
        record(db, user.username, "kode ditolak")
        # Dikembalikan, bukan dilempar, supaya catatan auditnya ikut tersimpan.
        return JSONResponse({"detail": REFUSED}, 404)
    for limiter, key in limiters:
        limiter.give_back(key)
    record(db, user.username, "pakai kartu", f"kartu {referral.consent_id}")
    exams.log_access(db, user, referral.consent.exam, "memakai kode", referral.consent)
    return summary(referral)


@router.get("", response_model=list[ReferralOut])
def list_referrals(db: Db, user: Staff):
    """Rujukan yang pernah dibuka RS ini, tanpa data pasien."""
    return [summary(referral) for referral in consents.list_referrals(db, user)]


@router.get("/{referral_id}", response_model=ReferralDetail)
def read_referral(referral_id: RowId, db: Db, user: Staff):
    """Dijawab 410 bila persetujuannya sudah dicabut atau berakhir."""
    referral = open_referral(db, user, referral_id, "membuka pemeriksaan")
    return summary(referral) | {"exam": referral.consent.exam}


@router.get("/{referral_id}/volume", response_class=Response)
def read_volume(referral_id: RowId, db: Db, user: Staff):
    """Bentuknya sama dengan citra pemeriksaan sendiri."""
    exam = open_referral(db, user, referral_id, "melihat citra").consent.exam
    db.commit()  # lepaskan kunci basis data sebelum menghitung citra
    return Response(viewing.volume_bytes(exam), media_type="application/octet-stream")


@router.get("/{referral_id}/markers", response_model=MarkersOut)
def read_markers(referral_id: RowId, db: Db, user: Staff):
    """Hasil penanda bantu. Bukan diagnosis."""
    exam = open_referral(db, user, referral_id, "memakai penanda").consent.exam
    has_reading = bool(exam.readings)
    db.commit()
    return viewing.markers(exam, has_reading)
