import time

import pytest
from fastapi.testclient import TestClient

from app.core.config import load
from app.core.security import Limiter

LOGIN = {"username": "pita", "password": "kata-sandi-uji"}


def test_changes_need_the_header(app, pita):
    """Situs lain bisa mengirim formulir, tetapi tidak bisa menambahkan header ini."""
    forged = TestClient(app, cookies={"eco_session": pita.cookies["eco_session"]})
    assert forged.get("/api/auth/me").status_code == 200
    body = {"anatomy": "kepala", "phantom": 1}
    for kind in ({"json": body}, {"data": body}, {"json": body, "headers": {"X-Requested-With": "XMLHttpRequest"}},
                 {"json": body, "headers": {"Origin": "http://jahat.example"}}):
        assert forged.post("/api/exams", **kind).status_code == 403
    assert forged.post("/api/auth/login", json=LOGIN).status_code == 403
    assert pita.get("/api/exams").json() == []


def test_form_encoded_bodies_are_not_accepted(pita):
    assert pita.post("/api/exams", data={"anatomy": "kepala", "phantom": 1}).status_code == 422


def test_pages_never_accept_changes(pita):
    for path in ("/", "/pemeriksaan/baru", "/pindai", "/akun"):
        assert pita.post(path, json={}).status_code == 405


def test_unknown_host_is_refused(app):
    assert TestClient(app, base_url="http://jahat.example").get("/api/health").status_code == 400


def test_large_and_chunked_bodies_are_refused(guest):
    assert guest.post("/api/auth/login", content=b"x" * 40_000).status_code == 413
    assert guest.post("/api/auth/login", content=iter([b"{}"])).status_code == 411


def test_security_headers_everywhere(app, guest, pita):
    responses = [guest.get("/api/health"), TestClient(app).post("/api/exams"), guest.get("/masuk"), pita.get("/"),
                 pita.get("/tidak-ada"), pita.get("/pindai")]
    for response in responses:
        policy = response.headers["content-security-policy"]
        assert "default-src 'self'" in policy and "unsafe" not in policy and "script-src" not in policy
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["cache-control"] == "no-store"
        assert "access-control-allow-origin" not in response.headers
    assert "camera=(self)" in responses[-1].headers["permissions-policy"]
    assert all("camera=()" in r.headers["permissions-policy"] for r in responses[:-1])


@pytest.mark.parametrize("path", ["/static/../main.py", "/static/%2e%2e/main.py", "/static/..%2fmain.py",
                                  "/static//app/main.py", "/static/"])
def test_static_files_stay_in_their_folder(guest, path):
    assert guest.get(path).status_code in (401, 404, 303)


def test_limiter_forgets_old_events():
    limiter = Limiter(limit=2, seconds=0.05)
    assert [limiter.take("a") for _ in range(3)] == [True, True, False]
    assert limiter.take("b")
    limiter.give_back("a")
    assert limiter.take("a") and not limiter.take("a")
    time.sleep(0.06)
    assert limiter.take("a")


@pytest.mark.parametrize("name,value", [("SESSION_HOURS", "0"), ("MAX_CONSENT_DAYS", "366"), ("COOKIE_SECURE", "ya"),
                                        ("TIMEZONE", "Kota/Karangan"), ("TIMEZONE", "../etc")])
def test_wrong_settings_stop_the_app(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name):
        load()
