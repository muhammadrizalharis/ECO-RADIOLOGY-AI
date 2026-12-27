import re
from concurrent.futures import ThreadPoolExecutor

from conftest import PASSWORD, REAL_COST, Client
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.database import now
from app.models import LoginSession, User

NEW = "kata-sandi-baru"


def test_session_cookie_is_protected(guest):
    cookie = guest.sign_in("pita").headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "; secure" not in cookie


def test_cookie_is_secure_when_asked(make_app):
    from conftest import fill
    app = make_app(cookie_secure=True)
    with TestClient(app):
        fill(app)
        assert "; secure" in Client(app).sign_in("pita").headers["set-cookie"].lower()


def test_there_is_no_registration(guest):
    assert guest.post("/api/auth/register", json={"username": "baru", "password": PASSWORD}).status_code in (404, 405)
    assert "Daftar" not in guest.get("/masuk").text


def test_wrong_password_and_unknown_user_look_the_same(guest):
    wrong, unknown = guest.sign_in("pita", "salah-sekali"), guest.sign_in("tidakada", "salah-sekali")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_login_is_blocked_after_five_failures(guest):
    for _ in range(5):
        assert guest.sign_in("pita", "salah-sekali").status_code == 401
    assert guest.sign_in("pita").status_code == 429
    assert guest.sign_in("dodi").status_code == 200


def test_attempts_sent_at_once_are_still_limited(app):
    with ThreadPoolExecutor(12) as pool:
        codes = list(pool.map(lambda _: Client(app).sign_in("pita", "salah-sekali").status_code, range(12)))
    assert codes.count(401) == 5 and codes.count(429) == 7


def test_guessing_across_many_accounts_is_blocked(guest):
    codes = [guest.sign_in(f"tebak{i}", "salah-sekali").status_code for i in range(51)]
    assert codes == [401] * 50 + [429]


def test_successful_logins_do_not_use_up_the_address_limit(guest):
    assert {guest.sign_in("pita").status_code for _ in range(60)} == {200}


def test_logout_ends_the_session_on_the_server(app, pita):
    token = pita.cookies["eco_session"]
    assert pita.post("/api/auth/logout", json={}).status_code == 204
    stolen = Client(app)
    stolen.cookies.set("eco_session", token)
    assert stolen.get("/api/auth/me").status_code == 401


def test_expired_session_is_refused(app, pita):
    with app.state.sessions.begin() as db:
        db.execute(update(LoginSession).values(expires_at=now()))
    assert pita.get("/api/auth/me").status_code == 401
    assert pita.get("/").headers["location"] == "/masuk"


def test_database_holds_no_password_or_token(app, pita):
    with app.state.sessions() as db:
        digests = db.scalars(select(LoginSession.digest)).all()
        hashes = db.scalars(select(User.password_hash)).all()
    assert pita.cookies["eco_session"] not in digests
    assert all(re.fullmatch(r"[0-9a-f]{32}:[0-9a-f]{128}", h) for h in hashes)
    assert len(set(hashes)) == len(hashes)
    assert REAL_COST["n"] * REAL_COST["r"] * 128 == 32 * 1024 * 1024


def test_changing_the_password_ends_other_sessions(app, pita):
    other = Client(app, "pita")
    body = {"old": PASSWORD, "new": NEW}
    assert pita.post("/api/auth/password", json={**body, "old": "salah-sekali"}).status_code == 400
    assert pita.post("/api/auth/password", json={**body, "new": PASSWORD}).status_code == 400
    assert pita.post("/api/auth/password", json=body).status_code == 204
    assert pita.get("/api/auth/me").status_code == 200
    assert other.get("/api/auth/me").status_code == 401
    assert other.sign_in("pita").status_code == 401
    assert other.sign_in("pita", NEW).status_code == 200


def test_temporary_password_must_be_changed_first(app, sari):
    created = sari.post("/api/manage/users", json={
        "username": "baru", "name": "Orang Baru", "role": "petugas", "hospital_id": 1}).json()
    baru = Client(app)
    assert baru.sign_in("baru", created["password"]).json()["temporary_password"] is True
    assert baru.get("/api/exams").status_code == 403
    assert baru.get("/pemeriksaan").headers["location"] == "/akun"
    assert baru.get("/akun").status_code == 200
    assert baru.post("/api/auth/password", json={"old": created["password"], "new": NEW}).status_code == 204
    assert baru.get("/api/exams").status_code == 200


def test_validation_errors_never_repeat_the_input(guest):
    response = guest.post("/api/auth/login", json={"username": "a b", "password": "rahasia" * 30})
    assert response.status_code == 422
    assert response.json()["fields"] == ["password", "username"]
    assert "rahasia" not in response.text
