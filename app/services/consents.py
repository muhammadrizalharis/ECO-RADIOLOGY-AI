"""Persetujuan pasien, kode kartu, dan rujukan. Penjelasannya ada di docs/PERSETUJUAN.md."""
import re
import secrets
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.database import now
from ..core.security import digest
from ..models import Consent, Exam, Hospital, Referral, User

# Tanpa I, L, O, dan U, supaya tidak tertukar saat kodenya diketik dari kartu.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
LENGTH = 20  # 20 huruf x 5 bit = 100 bit acak


class ConsentError(ValueError):
    """Pesannya aman ditampilkan ke pengguna."""


def new_code() -> str:
    letters = "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
    return "ECO-" + "-".join(letters[i:i + 4] for i in range(0, LENGTH, 4))


def normalize(text: str) -> str:
    """Buang awalan, tanda baca, dan spasi, lalu perbaiki huruf yang sering salah baca."""
    letters = re.sub(r"[^A-Z0-9]", "", text.upper()).translate(str.maketrans("ILO", "110"))
    return letters.removeprefix("EC0") if len(letters) == LENGTH + 3 else letters


def create_consent(db: Session, user: User, exam: Exam, days: int, only_hospital_id: int | None = None,
                   ) -> tuple[Consent, str]:
    """Kembalikan persetujuan dan kodenya. Ini satu-satunya saat kodenya diketahui."""
    if only_hospital_id is not None:
        target = db.get(Hospital, only_hospital_id)
        if target is None or not target.active or target.id == user.hospital_id:
            raise ConsentError("Rumah sakit tujuan tidak bisa dipilih.")
    code = new_code()
    consent = Consent(exam=exam, digest=digest(normalize(code)), only_hospital_id=only_hospital_id,
                      created_by_id=user.id, expires_at=now() + timedelta(days=days))
    db.add(consent)
    db.flush()
    return consent, code


def list_consents(db: Session, exam: Exam) -> list[Consent]:
    return list(db.scalars(select(Consent).where(Consent.exam_id == exam.id).order_by(Consent.id.desc())))


def find_consent(db: Session, user: User, consent_id: int) -> Consent | None:
    """Hanya RS asal yang bisa mengelola persetujuannya."""
    return db.scalar(select(Consent).join(Consent.exam).where(
        Consent.id == consent_id, Exam.hospital_id == user.hospital_id))


def revoke(consent: Consent) -> bool:
    """Cabut persetujuan. False bila memang sudah tidak berlaku."""
    if consent.status != "berlaku":
        return False
    consent.revoked_at = now()
    return True


def redeem(db: Session, user: User, text: str) -> Referral | None:
    """Tukar kode dengan rujukan. Kode salah, dicabut, kedaluwarsa, dan milik RS lain dijawab sama."""
    consent = db.scalar(select(Consent).where(Consent.digest == digest(normalize(text))))
    if consent is None or not consent.usable:
        return None
    if consent.exam.hospital_id == user.hospital_id:
        raise ConsentError("Pemeriksaan ini milik rumah sakit Anda sendiri. Buka dari menu Pemeriksaan.")
    if consent.only_hospital_id not in (None, user.hospital_id):
        return None
    referral = db.scalar(select(Referral).where(
        Referral.consent_id == consent.id, Referral.hospital_id == user.hospital_id))
    if referral is None:
        referral = Referral(consent=consent, hospital_id=user.hospital_id)
        db.add(referral)
        db.flush()
    return referral


def find_referral(db: Session, user: User, referral_id: int) -> Referral | None:
    """Rujukan milik RS pengguna, termasuk yang persetujuannya sudah habis. Periksa `consent.usable`."""
    return db.scalar(select(Referral).where(
        Referral.id == referral_id, Referral.hospital_id == user.hospital_id))


def list_referrals(db: Session, user: User, limit: int = 100) -> list[Referral]:
    return list(db.scalars(
        select(Referral).where(Referral.hospital_id == user.hospital_id).order_by(Referral.id.desc()).limit(limit)))
