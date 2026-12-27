"""Angka dan daftar singkat untuk halaman depan."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.database import now
from ..models import AccessEntry, AuditEntry, Consent, Exam, Hospital, Referral, User
from .exams import list_exams


def _count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count(model.id)).where(*conditions))


def for_staff(db: Session, user: User) -> dict:
    mine, moment = user.hospital_id, now()
    alive = Consent.revoked_at.is_(None) & (Consent.expires_at > moment)
    own = Consent.exam_id.in_(select(Exam.id).where(Exam.hospital_id == mine))
    waiting, waiting_total = list_exams(db, user, status="menunggu")
    visits = select(AccessEntry).join(Exam, Exam.id == AccessEntry.exam_id).where(
        Exam.hospital_id == mine, AccessEntry.hospital_id != mine).order_by(AccessEntry.id.desc()).limit(6)
    return {
        "numbers": [
            ("Pemeriksaan", _count(db, Exam, Exam.hospital_id == mine), "/pemeriksaan"),
            ("Menunggu bacaan", waiting_total, "/pemeriksaan?status=menunggu"),
            ("Kartu yang berlaku", _count(db, Consent, own, alive), "/pemeriksaan"),
            ("Rujukan yang bisa dibuka", _count(
                db, Referral, Referral.hospital_id == mine,
                Referral.consent_id.in_(select(Consent.id).join(Consent.exam).join(Exam.hospital)
                                        .where(alive, Hospital.active))), "/rujukan"),
        ],
        "waiting": waiting[:6],
        "visits": list(db.scalars(visits)),
    }


def for_admin(db: Session) -> dict:
    yesterday = now() - timedelta(hours=24)
    return {
        "numbers": [
            ("Rumah sakit aktif", _count(db, Hospital, Hospital.active), "/kelola/rs"),
            ("Pengguna aktif", _count(db, User, User.active), "/kelola/pengguna"),
            ("Gagal masuk 24 jam", _count(
                db, AuditEntry, AuditEntry.action == "gagal masuk", AuditEntry.at > yesterday),
             "/kelola/audit?tindakan=gagal+masuk"),
            ("Kode ditolak 24 jam", _count(
                db, AuditEntry, AuditEntry.action == "kode ditolak", AuditEntry.at > yesterday),
             "/kelola/audit?tindakan=kode+ditolak"),
        ],
    }
