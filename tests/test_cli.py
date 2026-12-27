import io
import sqlite3
import sys

import isi_demo
import pytest
from conftest import PASSWORD, Client
from fastapi.testclient import TestClient

from app import cli


@pytest.fixture
def database(tmp_path, monkeypatch):
    file = tmp_path / "uji.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{file}")
    monkeypatch.setenv("ALLOWED_HOSTS", "testserver")
    return file


def type_in(monkeypatch, text: bytes):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text)))


def test_first_admin_can_sign_in(database, make_app, monkeypatch, capsys):
    type_in(monkeypatch, PASSWORD.encode() + b"\n")
    cli.main(["buat-admin", "Bos", "Admin Rekaan", "--rs", "RS Karangan Mawar"])
    assert "Admin bos siap" in capsys.readouterr().out
    app = make_app(database_url=f"sqlite:///{database}")
    with TestClient(app):
        me = Client(app).sign_in("bos").json()
    assert me["role"] == "admin" and me["hospital"]["name"] == "RS Karangan Mawar"


@pytest.mark.parametrize("username,password", [("bos", "pendek"), ("b o s", PASSWORD)])
def test_invalid_admin_is_refused(database, monkeypatch, username, password):
    type_in(monkeypatch, password.encode())
    with pytest.raises(SystemExit, match="Belum benar"):
        cli.main(["buat-admin", username, "Admin Rekaan"])


def test_backup_and_restore(database, make_app, monkeypatch, capsysbinary):
    app = make_app(database_url=f"sqlite:///{database}")
    from conftest import fill
    with TestClient(app):
        fill(app)
        client = Client(app, "pita")
        client.new_exam()
        capsysbinary.readouterr()
        cli.main(["cadangkan"])
        copy = capsysbinary.readouterr().out
        client.new_exam()
    type_in(monkeypatch, copy)
    cli.main(["pulihkan"])
    with TestClient(app):
        assert client.get("/api/auth/me").status_code == 401, "sesi dari cadangan tidak boleh hidup lagi"
        assert len(Client(app, "pita").get("/api/exams").json()) == 1
    assert sorted(p.suffix for p in database.parent.iterdir()) in ([".db"], [".db", ".db-shm", ".db-wal"])


@pytest.mark.parametrize("content", [b"bukan basis data", b"SQLite format 3\0" + b"x" * 5000, b""])
def test_restoring_junk_changes_nothing(database, monkeypatch, content):
    database.write_bytes(b"isi lama")
    type_in(monkeypatch, content)
    with pytest.raises(SystemExit, match="bukan basis data ECO"):
        cli.main(["pulihkan"])
    assert database.read_bytes() == b"isi lama" and len(list(database.parent.iterdir())) == 1


def test_demo_data_fills_an_empty_database_once(database, capsys):
    assert isi_demo.main() == 0
    assert "Kata sandi semuanya:" in capsys.readouterr().out
    assert isi_demo.main() == 1
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT count(*) FROM exams").fetchone() == (15,)
        assert db.execute("SELECT count(*) FROM referrals").fetchone() == (6,)
