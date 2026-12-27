from datetime import datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base, now
from .user import Hospital, User


class Exam(Base):
    """Satu pemeriksaan. Citranya tidak disimpan: bagian tubuh dan nomor phantom sudah menentukannya."""

    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(primary_key=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"), index=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    patient_name: Mapped[str] = mapped_column(String(60))
    patient_age: Mapped[int]
    anatomy: Mapped[str] = mapped_column(String(20))
    phantom: Mapped[int]
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(default=now)
    hospital: Mapped[Hospital] = relationship(lazy="joined")
    created_by: Mapped[User] = relationship()
    readings: Mapped[list["Reading"]] = relationship(order_by="Reading.id.desc()")

    @property
    def reading(self) -> "Reading | None":
        """Bacaan yang berlaku, yaitu yang paling baru."""
        return self.readings[0] if self.readings else None


class Reading(Base):
    """Bacaan dokter. Perbaikan ditulis sebagai baris baru, jadi yang lama tetap bisa dilihat."""

    __tablename__ = "readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    findings: Mapped[str] = mapped_column(Text)
    impression: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now)
    doctor: Mapped[User] = relationship()
