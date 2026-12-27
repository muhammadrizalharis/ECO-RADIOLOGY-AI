"""Pengaturan aplikasi, dibaca dari variabel lingkungan. Daftarnya ada di docs/PENGATURAN.md."""
import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo


def _number(name: str, default: int, low: int, high: int) -> int:
    value = int(os.environ.get(name, default))
    if not low <= value <= high:
        raise ValueError(f"{name} harus di antara {low} dan {high}")
    return value


def _flag(name: str, default: bool) -> bool:
    value = os.environ.get(name, "true" if default else "false").lower()
    if value not in {"true", "false"}:
        raise ValueError(f"{name} harus true atau false")
    return value == "true"


def _timezone(name: str, default: str) -> str:
    value = os.environ.get(name, default)
    try:
        ZoneInfo(value)
    except (LookupError, ValueError):
        raise ValueError(f"{name} bukan nama zona waktu, contohnya {default}") from None
    return value


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///eco-radiology.db"
    session_hours: int = 8
    max_consent_days: int = 90
    cookie_secure: bool = False
    allowed_hosts: tuple[str, ...] = ("localhost", "127.0.0.1")
    timezone: str = "Asia/Makassar"


def load() -> Settings:
    hosts = os.environ.get("ALLOWED_HOSTS", ",".join(Settings.allowed_hosts))
    return Settings(
        database_url=os.environ.get("DATABASE_URL", Settings.database_url),
        session_hours=_number("SESSION_HOURS", Settings.session_hours, 1, 72),
        max_consent_days=_number("MAX_CONSENT_DAYS", Settings.max_consent_days, 1, 365),
        cookie_secure=_flag("COOKIE_SECURE", Settings.cookie_secure),
        allowed_hosts=tuple(h.strip() for h in hosts.split(",") if h.strip()),
        timezone=_timezone("TIMEZONE", Settings.timezone),
    )
