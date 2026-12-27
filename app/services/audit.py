"""Membaca catatan audit, termasuk sebagai CSV."""
import csv
import io

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import AuditEntry


def list_audit(db: Session, action: str = "", limit: int = 100) -> list[AuditEntry]:
    query = select(AuditEntry).order_by(AuditEntry.id.desc()).limit(limit)
    return list(db.scalars(query.where(AuditEntry.action == action) if action else query))


def list_actions(db: Session) -> list[str]:
    return list(db.scalars(select(AuditEntry.action).distinct().order_by(AuditEntry.action)))


def _cell(value: str) -> str:
    """Excel menjalankan sel yang diawali tanda ini sebagai rumus, jadi dinetralkan dengan kutip."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def to_csv(entries: list[AuditEntry]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["waktu_utc", "pelaku", "tindakan", "rincian"])
    for entry in entries:
        writer.writerow([entry.at.isoformat(timespec="seconds"), *map(_cell, (entry.actor, entry.action, entry.detail))])
    return out.getvalue()
