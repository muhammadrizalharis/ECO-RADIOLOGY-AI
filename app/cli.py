"""Perintah pengelola.

    python -m app.cli buat-admin NAMA_PENGGUNA "Nama Lengkap" --rs "Nama RS"
    python -m app.cli cadangkan > cadangan.db
    python -m app.cli pulihkan < cadangan.db      (hentikan aplikasinya dulu)
"""
import argparse
import getpass
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from .core.config import load
from .core.database import Base, make_engine
from .models import Hospital, Role, record
from .schemas.account import NewAdmin
from .services.accounts import AccountError, create_user, save_hospital


def create_admin(username: str, name: str, hospital: str) -> str:
    # Kata sandi diketik, bukan ditulis di perintah, supaya tidak tersimpan di riwayat terminal.
    typed = getpass.getpass("Kata sandi (min. 10 huruf): ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    try:
        data = NewAdmin(username=username, name=name, password=typed, hospital=hospital)
    except ValidationError as error:
        sys.exit("Belum benar: " + ", ".join(str(e["loc"][0]) for e in error.errors()))
    engine = make_engine(load().database_url)
    Base.metadata.create_all(engine)
    try:
        with sessionmaker(engine).begin() as db:
            place = db.scalar(select(Hospital).where(Hospital.name == data.hospital))
            place = place or save_hospital(db, data.hospital, "Kota Karangan")
            create_user(db, place, data.username, data.name, data.password, Role.ADMIN)
            record(db, data.username, "tambah admin", "lewat terminal")
    except AccountError as error:
        sys.exit(str(error))
    return f"Admin {data.username} siap dipakai."


def _checked(path: str) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    try:
        intact = connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master")}
    except sqlite3.DatabaseError:
        intact, tables = False, set()
    if not intact or not set(Base.metadata.tables) <= tables:
        sys.exit("Berkas ini rusak atau bukan basis data ECO-RADIOLOGY.")
    return connection


def backup(database: Path) -> None:
    """Fitur backup SQLite menghasilkan salinan yang utuh walau ada yang sedang menulis."""
    with tempfile.NamedTemporaryFile(dir=database.parent, suffix=".salinan") as copy:
        source, target = sqlite3.connect(f"file:{database}?mode=ro", uri=True), sqlite3.connect(copy.name)
        source.backup(target)
        target.close()
        _checked(copy.name).close()
        sys.stdout.buffer.write(Path(copy.name).read_bytes())


def restore(database: Path) -> None:
    """Berkas baru diperiksa dulu, lalu menggantikan yang lama dalam satu langkah."""
    handle, name = tempfile.mkstemp(dir=database.parent, suffix=".pulih")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(sys.stdin.buffer.read())
        connection = _checked(name)
        # Sesi lama tidak ikut hidup lagi: bisa jadi sudah diakhiri setelah cadangan dibuat.
        connection.execute("DELETE FROM login_sessions")
        connection.commit()
        connection.close()
        for leftover in ("-wal", "-shm"):
            Path(f"{database}{leftover}").unlink(missing_ok=True)
        os.replace(name, database)
    finally:
        for leftover in ("", "-wal", "-shm"):
            Path(f"{name}{leftover}").unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Pengelolaan ECO-RADIOLOGY")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("buat-admin", help="membuat akun admin, dan RS-nya bila belum ada")
    admin.add_argument("username")
    admin.add_argument("name")
    admin.add_argument("--rs", default="RS Karangan Pusat", help="rumah sakit admin ini")
    commands.add_parser("cadangkan", help="tulis salinan basis data ke keluaran")
    commands.add_parser("pulihkan", help="ganti basis data dengan salinan dari masukan")
    args = parser.parse_args(argv)
    if args.command == "buat-admin":
        print(create_admin(args.username, args.name, args.rs))
        return
    database = Path(make_url(load().database_url).database)
    backup(database) if args.command == "cadangkan" else restore(database)


if __name__ == "__main__":
    main()
