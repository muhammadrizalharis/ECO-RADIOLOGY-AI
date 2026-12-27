import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.core import security
from app.core.config import Settings
from app.main import create_app
from app.models import Role
from app.services.accounts import create_user, save_hospital

PASSWORD = "kata-sandi-uji"
# Biaya scrypt yang sebenarnya diperiksa di test_auth.py. Di sini diperkecil supaya tes cepat.
REAL_COST = dict(security._COST)
security._COST["n"] = 2**4

PEOPLE = [
    ("pita", "Melati", Role.OFFICER), ("dodi", "Melati", Role.DOCTOR), ("sari", "Melati", Role.ADMIN),
    ("kiki", "Kenanga", Role.OFFICER), ("danu", "Kenanga", Role.DOCTOR), ("ayu", "Anggrek", Role.OFFICER),
]


class Client(TestClient):
    """Peramban satu pengguna: header wajib ikut terkirim dan cookie tersimpan."""

    def __init__(self, app, username=None):
        super().__init__(app, headers={"X-Requested-With": "eco"}, follow_redirects=False)
        if username:
            assert self.sign_in(username).status_code == 200

    def sign_in(self, username, password=PASSWORD):
        return self.post("/api/auth/login", json={"username": username, "password": password})

    def new_exam(self, **changes) -> int:
        response = self.post("/api/exams", json={"anatomy": "kepala", "phantom": 12, **changes})
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def new_card(self, exam_id, **changes) -> dict:
        response = self.post(f"/api/exams/{exam_id}/consents", json={"days": 7, "agreed": True, **changes})
        assert response.status_code == 201, response.text
        return response.json()

    def redeem(self, code):
        return self.post("/api/referrals", json={"code": code})


@pytest.fixture
def make_app(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path}/uji.db", allowed_hosts=("testserver",))

    def build(**changes):
        return create_app(dataclasses.replace(settings, **changes))
    return build


def fill(app) -> None:
    with app.state.sessions.begin() as db:
        hospitals = {name: save_hospital(db, f"RS Karangan {name}", "Kota Uji")
                     for name in ("Melati", "Kenanga", "Anggrek")}
        for username, hospital, role in PEOPLE:
            create_user(db, hospitals[hospital], username, username.title(), PASSWORD, role)


@pytest.fixture
def app(make_app):
    app = make_app()
    with TestClient(app):
        fill(app)
        yield app


@pytest.fixture
def guest(app):
    return Client(app)


@pytest.fixture
def pita(app):
    """Petugas RS Melati, tempat pemeriksaan dibuat."""
    return Client(app, "pita")


@pytest.fixture
def dodi(app):
    """Dokter RS Melati."""
    return Client(app, "dodi")


@pytest.fixture
def danu(app):
    """Dokter RS Kenanga, yang menerima rujukan."""
    return Client(app, "danu")


@pytest.fixture
def ayu(app):
    """Petugas RS Anggrek, yang tidak pernah diberi persetujuan."""
    return Client(app, "ayu")


@pytest.fixture
def sari(app):
    """Admin."""
    return Client(app, "sari")
