import csv
import io

import pytest
from conftest import PASSWORD, Client


def user_id(client):
    return client.get("/api/auth/me").json()["id"]


def new_user(sari, **changes):
    return sari.post("/api/manage/users", json={
        "username": "baru", "name": "Orang Baru", "role": "petugas", "hospital_id": 1, **changes})


@pytest.mark.parametrize("changes", [
    {"username": "ab"}, {"username": "a b c"}, {"username": "../etc"}, {"username": "x" * 33}, {"name": "<script>"},
    {"name": "=1+1"}, {"name": ""}, {"role": "superadmin"}])
def test_invalid_user(sari, changes):
    assert new_user(sari, **changes).status_code == 422


def test_username_is_unique_and_ignores_case(sari):
    assert new_user(sari, username="PITA").status_code == 409
    assert new_user(sari, hospital_id=99).status_code == 404


def test_the_last_admin_cannot_be_removed(sari):
    me = user_id(sari)
    for change in ({"role": "petugas", "active": True}, {"role": "admin", "active": False}):
        assert sari.put(f"/api/manage/users/{me}", json=change).status_code == 409
    home = sari.get("/api/auth/me").json()["hospital"]
    assert sari.put(f"/api/manage/hospitals/{home['id']}", json={**home, "active": False}).status_code == 409


def test_disabling_an_account_ends_its_session(app, sari, pita):
    assert sari.put(f"/api/manage/users/{user_id(pita)}", json={"role": "petugas", "active": False}).status_code == 200
    assert pita.get("/api/auth/me").status_code == 401
    assert pita.sign_in("pita").json() == {"detail": "Nama pengguna atau kata sandi salah."}


def test_resetting_a_password_ends_sessions_and_needs_a_change(app, sari, pita):
    fresh = sari.post(f"/api/manage/users/{user_id(pita)}/password", json={}).json()["password"]
    assert pita.get("/api/auth/me").status_code == 401
    assert pita.sign_in("pita", PASSWORD).status_code == 401
    assert Client(app).sign_in("pita", fresh).json()["temporary_password"] is True


def test_hospital_names_are_unique(sari):
    body = {"name": "RS Karangan Mawar", "city": "Kota Uji"}
    assert sari.post("/api/manage/hospitals", json=body).status_code == 201
    assert sari.post("/api/manage/hospitals", json={**body, "name": "rs karangan mawar"}).status_code == 409
    assert "RS Karangan Mawar" in sari.get("/kelola/rs").text


def test_actions_are_audited_without_patient_names(sari, pita):
    number = pita.new_exam()
    card = pita.new_card(number)
    pita.redeem("salah")
    new_user(sari)
    page = sari.get("/kelola/audit").text
    for text in ("buat pemeriksaan", f"kartu {card['id']}", "kode ditolak", "baru: petugas"):
        assert text in page
    assert pita.get(f"/api/exams/{number}").json()["patient_name"] not in page
    assert "buat pemeriksaan" not in sari.get("/kelola/audit?tindakan=masuk").text.split("<tbody>")[1]


def test_csv_cells_are_not_formulas(app, sari):
    from app.models import record
    with app.state.sessions.begin() as db:
        for text in ("=1+1", "+1", "-1", "@SUM(A1)", "\t=1", "biasa"):
            record(db, "pita", "uji", text)
    response = sari.get("/api/manage/audit.csv?action=uji")
    assert "attachment" in response.headers["content-disposition"]
    details = [row["rincian"] for row in csv.DictReader(io.StringIO(response.text))]
    assert details == ["biasa", "'\t=1", "'@SUM(A1)", "'-1", "'+1", "'=1+1"]
