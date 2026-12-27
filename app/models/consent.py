from datetime import datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base, now
from .exam import Exam
from .user import Hospital, User


class Consent(Base):
    """Persetujuan pasien untuk satu pemeriksaan, diwakili satu kartu. Kodenya hanya disimpan sidiknya."""

    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), index=True)
    digest: Mapped[str] = mapped_column(String(64), unique=True)
    only_hospital_id: Mapped[int | None] = mapped_column(ForeignKey("hospitals.id"))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]
    exam: Mapped[Exam] = relationship(lazy="joined")
    only_hospital: Mapped[Hospital | None] = relationship()

    @property
    def status(self) -> str:
        if self.revoked_at:
            return "dicabut"
        return "berlaku" if self.expires_at > now() else "berakhir"

    @property
    def usable(self) -> bool:
        # RS asal yang dinonaktifkan tidak bisa lagi mencabut kartunya, jadi kartunya ikut berhenti.
        return self.status == "berlaku" and self.exam.hospital.active


class Referral(Base):
    """RS rujukan yang sudah memakai kode. Tetap diperiksa terhadap persetujuannya setiap kali dibuka."""

    __tablename__ = "referrals"
    __table_args__ = (UniqueConstraint("consent_id", "hospital_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    consent_id: Mapped[int] = mapped_column(ForeignKey("consents.id"))
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), index=True)
    opened_at: Mapped[datetime] = mapped_column(default=now)
    consent: Mapped[Consent] = relationship(lazy="joined")


class AccessEntry(Base):
    """Siapa membuka pemeriksaan mana. RS asal melihat semuanya di halaman pemeriksaan."""

    __tablename__ = "access_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(default=now)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"))
    consent_id: Mapped[int | None] = mapped_column(ForeignKey("consents.id"))
    action: Mapped[str] = mapped_column(String(30))
    user: Mapped[User] = relationship(lazy="joined")
    hospital: Mapped[Hospital] = relationship(lazy="joined")
