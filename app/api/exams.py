"""Pemeriksaan milik RS sendiri: citra, bacaan, dan kartu persetujuan."""
from base64 import b64encode
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response

from ..imaging.qr import svg
from ..models import Exam, record
from ..schemas.account import RowId
from ..schemas.exam import ConsentOut, ExamOut, ExamSummary, MarkersOut, NewConsent, NewExam, NewReading
from ..services import consents, exams, viewing
from .deps import Db, Doctor, Officer, Staff

router = APIRouter(prefix="/api", tags=["pemeriksaan"])


def own_exam(db: Db, user: Staff, exam_id: RowId) -> Exam:
    exam = exams.find_exam(db, user, exam_id)
    if exam is None:
        raise HTTPException(404, "Pemeriksaan tidak ditemukan.")
    return exam


@router.get("/exams", response_model=list[ExamSummary])
def list_exams(db: Db, user: Staff, q: str = Query("", max_length=60), page: int = Query(1, ge=1, le=10_000),
               status: Literal["", "menunggu", "selesai"] = ""):
    """Dua puluh per halaman, yang terbaru di depan."""
    return exams.list_exams(db, user, q, status, page)[0]


@router.post("/exams", response_model=ExamSummary, status_code=201)
def create_exam(data: NewExam, db: Db, user: Officer):
    """Khusus petugas. Nama dan umur pasien dibuat aplikasi, tidak bisa dikirim."""
    exam = exams.create_exam(db, user, data.anatomy, data.phantom, data.note)
    record(db, user.username, "buat pemeriksaan", f"#{exam.id}")
    return exam


@router.get("/exams/{exam_id}", response_model=ExamOut)
def read_exam(exam_id: RowId, db: Db, user: Staff):
    exam = own_exam(db, user, exam_id)
    exams.log_access(db, user, exam, "membuka pemeriksaan")
    return exam


@router.get("/exams/{exam_id}/volume", response_class=Response)
def read_volume(exam_id: RowId, db: Db, user: Staff):
    """Semua irisan sebagai int16 little-endian (irisan, baris, kolom) dalam satuan HU."""
    exam = own_exam(db, user, exam_id)
    exams.log_access(db, user, exam, "melihat citra")
    db.commit()  # lepaskan kunci basis data sebelum menghitung citra
    return Response(viewing.volume_bytes(exam), media_type="application/octet-stream")


@router.get("/exams/{exam_id}/markers", response_model=MarkersOut)
def read_markers(exam_id: RowId, db: Db, user: Staff):
    """Hasil penanda bantu. Bukan diagnosis."""
    exam = own_exam(db, user, exam_id)
    exams.log_access(db, user, exam, "memakai penanda")
    has_reading = bool(exam.readings)
    db.commit()
    return viewing.markers(exam, has_reading)


@router.post("/exams/{exam_id}/readings", status_code=201)
def add_reading(exam_id: RowId, data: NewReading, db: Db, user: Doctor) -> dict:
    """Khusus dokter. Bacaan lama tidak ditimpa."""
    exam = own_exam(db, user, exam_id)
    reading = exams.add_reading(db, user, exam, data.findings, data.impression)
    record(db, user.username, "tulis bacaan", f"#{exam.id}")
    return {"id": reading.id}


@router.post("/exams/{exam_id}/consents", response_model=ConsentOut, status_code=201)
def create_consent(exam_id: RowId, data: NewConsent, request: Request, db: Db, user: Officer):
    """Khusus petugas. Kode dan gambar QR hanya ada di jawaban ini."""
    exam, longest = own_exam(db, user, exam_id), request.app.state.settings.max_consent_days
    if data.days > longest:
        raise HTTPException(422, f"Masa berlaku paling lama {longest} hari.")
    try:
        consent, code = consents.create_consent(db, user, exam, data.days, data.only_hospital_id)
    except consents.ConsentError as error:
        raise HTTPException(422, str(error)) from None
    record(db, user.username, "buat kartu", f"kartu {consent.id}, pemeriksaan #{exam.id}, {data.days} hari")
    image = "data:image/svg+xml;base64," + b64encode(svg(code).encode()).decode()
    return ConsentOut(id=consent.id, code=code, qr=image, expires_at=consent.expires_at)


@router.post("/consents/{consent_id}/revoke", status_code=204)
def revoke_consent(consent_id: RowId, db: Db, user: Officer):
    """Khusus petugas RS asal. Berlaku seketika untuk semua RS rujukan."""
    consent = consents.find_consent(db, user, consent_id)
    if consent is None:
        raise HTTPException(404, "Kartu tidak ditemukan.")
    if not consents.revoke(consent):
        raise HTTPException(409, "Kartu ini memang sudah tidak berlaku.")
    record(db, user.username, "cabut kartu", f"kartu {consent.id}, pemeriksaan #{consent.exam_id}")
