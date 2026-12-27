"""Koneksi basis data."""
from datetime import UTC, datetime

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def now() -> datetime:
    """Waktu UTC tanpa zona, karena SQLite tidak menyimpan zona waktu."""
    return datetime.now(UTC).replace(tzinfo=None)


def make_engine(url: str) -> Engine:
    engine = create_engine(url)

    @event.listens_for(engine, "connect")
    def connect(connection, _record):
        connection.isolation_level = None  # BEGIN dikirim sendiri di bawah
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA busy_timeout = 20000")

    @event.listens_for(engine, "begin")
    def begin(connection):
        # Kunci tulis diambil sejak awal, sehingga "periksa kuota lalu simpan" tidak bisa disela.
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine
