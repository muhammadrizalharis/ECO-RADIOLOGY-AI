"""Pemeriksaan milik satu rumah sakit dan catatan aksesnya.

Semua pencarian di sini disaring menurut RS pengguna. Jalan satu-satunya ke pemeriksaan RS lain adalah
rujukan di consents.py.
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..models import AccessEntry, Consent, Exam, Reading, User
from .patients import invent

PAGE = 20


def create_exam(db: Session, user: User, anatomy: str, phantom: int, note: str = "") -> Exam:
    name, age = invent()
    exam = Exam(hospital=user.hospital, created_by=user, patient_name=name, patient_age=age, anatomy=anatomy,
                phantom=phantom, note=note)
    db.add(exam)
    db.flush()
    return exam


def find_exam(db: Session, user: User, exam_id: int) -> Exam | None:
    return db.scalar(select(Exam).where(Exam.id == exam_id, Exam.hospital_id == user.hospital_id))


def list_exams(db: Session, user: User, search: str = "", status: str = "", page: int = 1) -> tuple[list[Exam], int]:
    """(isi satu halaman, jumlah seluruhnya)"""
    query = select(Exam).where(Exam.hospital_id == user.hospital_id)
    if search:
        query = query.where(Exam.patient_name.icontains(search, autoescape=True))
    if status:
        has_reading = select(Reading.id).where(Reading.exam_id == Exam.id).exists()
        query = query.where(has_reading if status == "selesai" else ~has_reading)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.options(selectinload(Exam.readings)).order_by(Exam.id.desc())
    return list(db.scalars(query.limit(PAGE).offset((page - 1) * PAGE))), total


def add_reading(db: Session, doctor: User, exam: Exam, findings: str, impression: str) -> Reading:
    reading = Reading(exam_id=exam.id, doctor=doctor, findings=findings, impression=impression)
    db.add(reading)
    db.flush()
    db.refresh(exam, ["readings"])
    return reading


def log_access(db: Session, user: User, exam: Exam, action: str, consent: Consent | None = None) -> None:
    db.add(AccessEntry(exam_id=exam.id, user=user, hospital_id=user.hospital_id, action=action,
                       consent_id=consent.id if consent else None))


def list_access(db: Session, exam: Exam, limit: int = 30) -> list[AccessEntry]:
    return list(db.scalars(
        select(AccessEntry).where(AccessEntry.exam_id == exam.id).order_by(AccessEntry.id.desc()).limit(limit)))
