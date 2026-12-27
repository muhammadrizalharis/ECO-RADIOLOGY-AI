from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..imaging.phantom import MAX_NUMBER
from .account import HospitalOut, RowId

Anatomy = Literal["kepala", "abdomen"]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]


class NewExam(BaseModel):
    anatomy: Anatomy
    phantom: int = Field(ge=1, le=MAX_NUMBER)
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""


class NewReading(BaseModel):
    findings: LongText
    impression: LongText


class NewConsent(BaseModel):
    days: int = Field(ge=1, le=365)
    only_hospital_id: RowId | None = None
    agreed: Literal[True]


class Code(BaseModel):
    code: Annotated[str, StringConstraints(min_length=1, max_length=80)]


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str


class ReadingOut(NewReading):
    model_config = ConfigDict(from_attributes=True)

    doctor: DoctorOut
    created_at: datetime


class ExamSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_name: str
    patient_age: int
    anatomy: str
    note: str
    created_at: datetime


class ExamOut(ExamSummary):
    hospital: HospitalOut
    readings: list[ReadingOut]


class ConsentOut(BaseModel):
    """`code` dan `qr` hanya ada di jawaban ini. Setelah itu kodenya tidak bisa ditampilkan lagi."""

    id: int
    code: str
    qr: str
    expires_at: datetime


class ReferralOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    opened_at: datetime
    status: str
    expires_at: datetime


class ReferralDetail(ReferralOut):
    exam: ExamOut


class FindingOut(BaseModel):
    kind: Literal["terang", "gelap"]
    box: tuple[int, int, int, int]
    slices: tuple[int, int]
    hu: float
    contrast: float


class LesionOut(BaseModel):
    kind: Literal["terang", "gelap"]
    box: tuple[int, int, int, int]
    slices: tuple[int, int]


class MarkersOut(BaseModel):
    """`answer` adalah letak lesi buatan yang sebenarnya. Kosong selama belum ada bacaan dokter."""

    findings: list[FindingOut]
    answer: list[LesionOut] | None
