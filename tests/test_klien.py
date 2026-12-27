"""Contoh klien dijalankan terhadap server sungguhan di port acak."""
import socket
import threading
import time

import klien
import pytest
import uvicorn
from conftest import PASSWORD, fill


@pytest.fixture
def address(make_app):
    app = make_app(allowed_hosts=("127.0.0.1",))
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        time.sleep(0.02)
    fill(app)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join()


def test_a_card_travels_between_two_hospitals(address, monkeypatch, capsys, tmp_path):
    monkeypatch.setattr("getpass.getpass", lambda _: PASSWORD)
    petugas = klien.Klien(address)
    petugas.masuk("pita", PASSWORD)
    petugas.json("POST", "/exams", {"anatomy": "abdomen", "phantom": 9})
    assert klien.main(["pita", "--alamat", address, "daftar"]) == 0
    assert klien.main(["pita", "--alamat", address, "kartu", "1"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    image = tmp_path / "irisan.pgm"
    assert klien.main(["danu", "--alamat", address, "buka", code, "--simpan", str(image)]) == 0
    assert "RS Karangan Melati, 16 irisan" in capsys.readouterr().out
    assert len(image.read_bytes()) == len("P5 192 192 255\n") + 192 * 192
    assert klien.main(["ayu", "--alamat", address, "buka", "salah"]) == 1
    assert "tidak dikenal" in capsys.readouterr().err
