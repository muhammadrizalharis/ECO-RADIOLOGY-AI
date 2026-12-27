"""Siapa boleh membuka apa. Setiap jalur diperiksa, termasuk yang ditambahkan nanti."""
import pytest
from conftest import Client

from app.web import pages

OPEN = {("GET", "/api/health"), ("POST", "/api/auth/login")}
OPEN_PAGES = {"/masuk"}
OFFICER, DOCTOR, ADMIN = {"petugas"}, {"dokter"}, {"admin"}
STAFF, ALL = OFFICER | DOCTOR, OFFICER | DOCTOR | ADMIN
API = {
    ("POST", "/api/auth/logout"): ALL,
    ("GET", "/api/auth/me"): ALL,
    ("POST", "/api/auth/password"): ALL,
    ("GET", "/api/phantoms/{anatomy}/{number}.png"): STAFF,
    ("GET", "/api/exams"): STAFF,
    ("POST", "/api/exams"): OFFICER,
    ("GET", "/api/exams/{exam_id}"): STAFF,
    ("GET", "/api/exams/{exam_id}/volume"): STAFF,
    ("GET", "/api/exams/{exam_id}/markers"): STAFF,
    ("POST", "/api/exams/{exam_id}/readings"): DOCTOR,
    ("POST", "/api/exams/{exam_id}/consents"): OFFICER,
    ("POST", "/api/consents/{consent_id}/revoke"): OFFICER,
    ("POST", "/api/referrals"): STAFF,
    ("GET", "/api/referrals"): STAFF,
    ("GET", "/api/referrals/{referral_id}"): STAFF,
    ("GET", "/api/referrals/{referral_id}/volume"): STAFF,
    ("GET", "/api/referrals/{referral_id}/markers"): STAFF,
    ("POST", "/api/manage/hospitals"): ADMIN,
    ("PUT", "/api/manage/hospitals/{hospital_id}"): ADMIN,
    ("POST", "/api/manage/users"): ADMIN,
    ("PUT", "/api/manage/users/{user_id}"): ADMIN,
    ("POST", "/api/manage/users/{user_id}/password"): ADMIN,
    ("GET", "/api/manage/audit.csv"): ADMIN,
}
PAGES = {
    "/": ALL, "/akun": ALL, "/bantuan": ALL, "/{rest:path}": ALL,
    "/pemeriksaan": STAFF, "/pemeriksaan/baru": OFFICER, "/pemeriksaan/{exam_id}": STAFF,
    "/pemeriksaan/{exam_id}/kartu": OFFICER, "/pindai": STAFF, "/rujukan": STAFF, "/rujukan/{referral_id}": STAFF,
    "/kelola/rs": ADMIN, "/kelola/pengguna": ADMIN, "/kelola/audit": ADMIN,
}
PERSON = {"petugas": "pita", "dokter": "dodi", "admin": "sari"}


def concrete(path):
    """Isi bagian berubah dengan nomor yang tidak ada, kecuali phantom yang memang selalu ada."""
    return path.replace("{anatomy}", "kepala").replace("{number}", "3").replace("{rest:path}", "entah").replace(
        "{exam_id}", "999").replace("{consent_id}", "999").replace("{referral_id}", "999").replace(
        "{hospital_id}", "999").replace("{user_id}", "999")


def test_every_route_is_listed_here(app):
    found = {(method.upper(), path) for path, item in app.openapi()["paths"].items() for method in item}
    assert found == set(API) | OPEN
    assert {route.path for route in pages.router.routes} == set(PAGES) | OPEN_PAGES


def test_everything_else_needs_a_session(guest):
    for method, path in API:
        assert guest.request(method, concrete(path), json={}).status_code == 401, (method, path)
    for path in PAGES:
        response = guest.get(concrete(path))
        assert (response.status_code, response.headers.get("location")) == (303, "/masuk"), path


@pytest.mark.parametrize("role", PERSON)
def test_roles(app, role):
    client = Client(app, PERSON[role])
    for (method, path), allowed in API.items():
        if path in ("/api/auth/logout", "/api/auth/password"):
            continue
        status = client.request(method, concrete(path), json={}).status_code
        assert (status == 403) == (role not in allowed), (method, path, status)
    for path, allowed in PAGES.items():
        assert (client.get(concrete(path)).status_code == 403) == (role not in allowed), path


@pytest.fixture
def exam_id(pita, dodi):
    number = pita.new_exam(note="catatan rahasia")
    body = {"findings": "Temuan rahasia", "impression": "Kesan rahasia"}
    assert dodi.post(f"/api/exams/{number}/readings", json=body).status_code == 201
    return number


def everything(kind, number):
    yield from (f"/api/{kind}/{number}{tail}" for tail in ("", "/volume", "/markers"))
    yield f"/{ {'exams': 'pemeriksaan', 'referrals': 'rujukan'}[kind] }/{number}"


def test_guessing_numbers_finds_nothing(app, danu, ayu, exam_id, pita):
    """Nomor pemeriksaan RS lain dijawab persis sama dengan nomor yang tidak ada."""
    card = pita.new_card(exam_id)
    for client in (danu, ayu):
        for real, missing in zip(everything("exams", exam_id), everything("exams", 999)):
            theirs, nothing = client.get(real), client.get(missing)
            assert theirs.status_code == nothing.status_code == 404
            assert theirs.text == nothing.text
        assert client.get("/api/exams").json() == []
        assert "rahasia" not in client.get("/pemeriksaan").text
        for referral in range(1, 4):
            assert client.get(f"/api/referrals/{referral}").status_code == 404
    body = {"findings": "Diubah orang lain", "impression": "Diubah"}
    assert danu.post(f"/api/exams/{exam_id}/readings", json=body).status_code == 404
    assert ayu.post(f"/api/exams/{exam_id}/consents", json={"days": 7, "agreed": True}).status_code == 404
    assert ayu.post(f"/api/consents/{card['id']}/revoke", json={}).status_code == 404
    assert ayu.get(f"/pemeriksaan/{exam_id}/kartu").status_code == 404


def test_the_card_opens_the_exam_for_one_hospital_only(danu, ayu, exam_id, pita):
    referral = danu.redeem(pita.new_card(exam_id)["code"]).json()["id"]
    for path in everything("referrals", referral):
        assert danu.get(path).status_code == 200
        assert ayu.get(path).status_code == 404
        assert pita.get(path).status_code == 404
    assert danu.get(f"/api/referrals/{referral}").json()["exam"]["readings"][0]["findings"] == "Temuan rahasia"
    # Rujukan tidak membuka jalur milik RS asal.
    assert danu.get(f"/api/exams/{exam_id}").status_code == 404


def test_search_stays_inside_the_hospital(app, pita, danu, exam_id):
    name = pita.get(f"/api/exams/{exam_id}").json()["patient_name"]
    assert len(pita.get("/api/exams", params={"q": name}).json()) == 1
    for q in (name, "%", "_", "' OR 1=1 --"):
        assert danu.get("/api/exams", params={"q": q}).json() == []
    assert pita.get("/api/exams", params={"q": "%"}).json() == []


def test_admin_cannot_read_exams(sari, exam_id):
    for path in everything("exams", exam_id):
        assert sari.get(path).status_code == 403
    assert "rahasia" not in sari.get("/").text + sari.get("/kelola/audit").text


def test_a_moved_role_takes_effect_immediately(app, sari, pita, exam_id):
    user_id = pita.get("/api/auth/me").json()["id"]
    assert sari.put(f"/api/manage/users/{user_id}", json={"role": "admin", "active": True}).status_code == 200
    assert pita.get(f"/api/exams/{exam_id}").status_code == 403
