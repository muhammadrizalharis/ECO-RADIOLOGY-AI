"""Semua tabel diimpor di sini supaya dikenali saat basis data dibuat."""
from .audit import AuditEntry, record
from .consent import AccessEntry, Consent, Referral
from .exam import Exam, Reading
from .user import Hospital, LoginSession, Role, User

__all__ = ["AccessEntry", "AuditEntry", "Consent", "Exam", "Hospital", "LoginSession", "Reading", "Referral", "Role",
           "User", "record"]
