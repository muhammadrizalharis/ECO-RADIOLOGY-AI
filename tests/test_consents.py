import re
from datetime import timedelta

import pytest
from conftest import Client
from sqlalchemy import select, update

from app.core.database import now
from app.models import AccessEntry, Consent
from app.services.consents import ALPHABET, new_code, normalize

REFUSED = "Kode tidak dikenal atau sudah tidak berlaku."


@pytest.fixture
def exam_id(pita):
    return pita.new_exam()


def expire(app):
    with app.state.sessions.begin() as db:
        db.execute(update(Consent).values(expires_at=now() - timedelta(seconds=1)))


def test_code_is_shown_once_and_only_its_digest_is_kept(app, pita, exam_id):
    card = pita.new_card(exam_id)
    assert re.fullmatch(rf"ECO(-[{ALPHABET}]{{4}}){{5}}", card["code"])
    assert card["qr"].startswith("data:image/svg+xml;base64,")
    with app.state.sessions() as db:
        connection = db.connection().connection.driver_connection
        dump = "\n".join(connection.iterdump())
    assert normalize(card["code"]) not in dump and card["code"] not in dump
    assert card["code"] not in pita.get(f"/pemeriksaan/{exam_id}").text


def test_codes_do_not_repeat():
    codes = {new_code() for _ in range(2000)}
    assert len(codes) == 2000
    assert set("".join(normalize(code) for code in codes)) == set(ALPHABET)


def test_typing_mistakes_that_are_forgiven():
    assert normalize("eco-0123-4567-89AB-CDEF-GHJK") == "0123456789ABCDEFGHJK"
    assert normalize(" ECO 0123 4567 89ab cdef ghjk ") == normalize("O1234567-89ABCDEFGHJK".replace("1", "I"))
    assert normalize("ECO") == "EC0"


def test_revoking_works_immediately_everywhere(danu, pita, exam_id):
    card = pita.new_card(exam_id)
    referral = danu.redeem(card["code"]).json()["id"]
    assert danu.get(f"/api/referrals/{referral}/volume").status_code == 200
    assert pita.post(f"/api/consents/{card['id']}/revoke", json={}).status_code == 204
    for tail in ("", "/volume", "/markers"):
        assert danu.get(f"/api/referrals/{referral}{tail}").status_code == 410
    page = danu.get(f"/rujukan/{referral}")
    name = pita.get(f"/api/exams/{exam_id}").json()["patient_name"]
    assert page.status_code == 410 and name not in page.text
    assert name not in danu.get("/rujukan").text
    assert danu.redeem(card["code"]).json() == {"detail": REFUSED}
    assert pita.post(f"/api/consents/{card['id']}/revoke", json={}).status_code == 409


def test_expiry_ends_access(app, danu, pita, exam_id):
    code = pita.new_card(exam_id, days=1)["code"]
    referral = danu.redeem(code).json()["id"]
    expire(app)
    assert danu.get(f"/api/referrals/{referral}").status_code == 410
    assert danu.redeem(code).status_code == 404
    assert danu.get("/api/referrals").json()[0]["status"] == "berakhir"


def test_all_refusals_look_the_same(app, danu, ayu, pita, exam_id):
    """Yang menebak tidak boleh tahu apakah kodenya pernah ada."""
    kenanga = danu.get("/api/auth/me").json()["hospital"]["id"]
    bound, revoked = pita.new_card(exam_id, only_hospital_id=kenanga), pita.new_card(exam_id)
    pita.post(f"/api/consents/{revoked['id']}/revoke", json={})
    answers = [ayu.redeem(new_code()), ayu.redeem(bound["code"]), ayu.redeem(revoked["code"])]
    expire(app)
    answers.append(ayu.redeem(bound["code"]))
    assert {(a.status_code, a.text) for a in answers} == {(404, answers[0].text)}


def test_card_bound_to_one_hospital(danu, ayu, pita, exam_id):
    kenanga = danu.get("/api/auth/me").json()["hospital"]["id"]
    code = pita.new_card(exam_id, only_hospital_id=kenanga)["code"]
    assert ayu.redeem(code).status_code == 404
    assert danu.redeem(code).status_code == 201


def test_wrong_requests_for_a_card(pita, exam_id):
    own = pita.get("/api/auth/me").json()["hospital"]["id"]
    for changes in ({"agreed": False}, {"days": 0}, {"days": 91}, {"only_hospital_id": own}, {"only_hospital_id": 99}):
        body = {"days": 7, "agreed": True, **changes}
        assert pita.post(f"/api/exams/{exam_id}/consents", json=body).status_code == 422, changes


def test_own_hospital_is_told_to_use_the_menu(pita, exam_id):
    assert pita.redeem(pita.new_card(exam_id)["code"]).status_code == 409


def test_using_the_card_twice_gives_the_same_referral(app, danu, pita, exam_id):
    code = pita.new_card(exam_id)["code"]
    assert danu.redeem(code).json()["id"] == danu.redeem(code).json()["id"] == Client(app, "kiki").redeem(code).json()["id"]


def test_guessing_codes_is_limited(app, danu):
    codes = [danu.redeem(new_code()).status_code for _ in range(11)]
    assert codes == [404] * 10 + [429]


def test_a_blocked_person_cannot_even_use_a_valid_code(danu, pita, exam_id):
    code = pita.new_card(exam_id)["code"]
    for _ in range(10):
        danu.redeem("salah")
    assert danu.redeem(code).status_code == 429


def test_correct_codes_do_not_use_up_the_limit(danu, pita, exam_id):
    code = pita.new_card(exam_id)["code"]
    assert {danu.redeem(code).status_code for _ in range(15)} == {201}


def test_every_access_is_recorded_and_visible(app, danu, pita, exam_id):
    card = pita.new_card(exam_id)
    referral = danu.redeem(card["code"]).json()["id"]
    for path in (f"/rujukan/{referral}", f"/api/referrals/{referral}/volume", f"/api/referrals/{referral}/markers"):
        danu.get(path)
    with app.state.sessions() as db:
        rows = db.scalars(select(AccessEntry).order_by(AccessEntry.id)).all()
    assert [row.action for row in rows] == ["memakai kode", "membuka pemeriksaan", "melihat citra", "memakai penanda"]
    assert {(row.user.username, row.consent_id) for row in rows} == {("danu", card["id"])}
    page = pita.get(f"/pemeriksaan/{exam_id}").text
    assert page.count("RS Karangan Kenanga ·") == 4 and f"lewat kartu {card['id']}" in page
    assert "RS Karangan Kenanga" in pita.get("/").text


def test_refused_access_is_not_recorded_as_access(app, ayu, exam_id):
    ayu.get(f"/api/exams/{exam_id}")
    ayu.redeem("salah")
    with app.state.sessions() as db:
        assert db.scalars(select(AccessEntry)).all() == []


def test_closing_a_hospital_stops_its_cards(danu, sari, pita, exam_id, app):
    code = pita.new_card(exam_id)["code"]
    referral = danu.redeem(code).json()["id"]
    boss = sari.post("/api/manage/users", json={
        "username": "admin-dua", "name": "Admin Dua", "role": "admin",
        "hospital_id": danu.get("/api/auth/me").json()["hospital"]["id"]})
    assert boss.status_code == 201
    home = pita.get("/api/auth/me").json()["hospital"]
    assert sari.put(f"/api/manage/hospitals/{home['id']}", json={**home, "active": False}).status_code == 200
    assert danu.get(f"/api/referrals/{referral}").status_code == 410
    assert danu.redeem(code).status_code == 404
    assert pita.get("/api/exams").status_code == 401 and pita.sign_in("pita").status_code == 401
