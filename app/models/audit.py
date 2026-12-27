from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..core.database import Base, now


class AuditEntry(Base):
    """Catatan tindakan penting untuk admin, tanpa nama pasien. Tidak ada jalur untuk mengubahnya."""

    __tablename__ = "audit"

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(default=now)
    actor: Mapped[str] = mapped_column(String(32))
    action: Mapped[str] = mapped_column(String(30), index=True)
    detail: Mapped[str] = mapped_column(String(200), default="")


def record(db: Session, actor: str, action: str, detail: str = "") -> None:
    db.add(AuditEntry(actor=actor, action=action, detail=detail[:200]))
