import struct

import numpy as np
import pytest

from app.imaging import build


def test_patient_is_always_invented(pita):
    response = pita.post("/api/exams", json={
        "anatomy": "kepala", "phantom": 3, "patient_name": "Nama Asli", "patient_age": 40, "hospital_id": 2})
    assert "Nama Asli" not in response.text
    assert response.json()["patient_name"].split()[-1] in {
        "Karangan", "Rekaan", "Contoh", "Khayalan", "Fiktif", "Dongeng", "Misalnya"}


@pytest.mark.parametrize("changes", [{"anatomy": "kaki"}, {"phantom": 0}, {"phantom": 10_000}, {"phantom": "../1"},
                                     {"note": "x" * 201}])
def test_invalid_exam(pita, changes):
    assert pita.post("/api/exams", json={"anatomy": "kepala", "phantom": 1, **changes}).status_code == 422


def test_volume_is_the_phantom_itself(pita):
    response = pita.get(f"/api/exams/{pita.new_exam(anatomy='abdomen', phantom=77)}/volume")
    assert response.headers["content-type"] == "application/octet-stream"
    received = np.frombuffer(response.content, dtype="<i2").reshape(16, 192, 192)
    assert np.array_equal(received, build("abdomen", 77).volume)


def test_preview_is_a_png(pita):
    image = pita.get("/api/phantoms/kepala/5.png")
    assert image.headers["content-type"] == "image/png"
    assert image.content[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", image.content[16:24]) == (192, 192)
    assert pita.get("/api/phantoms/kepala/0.png").status_code == 422


def test_answer_is_hidden_until_there_is_a_reading(pita, dodi):
    number = pita.new_exam(phantom=1)  # nomor ini punya lesi terang
    before = pita.get(f"/api/exams/{number}/markers").json()
    assert before["answer"] is None and before["findings"][0]["kind"] == "terang"
    dodi.post(f"/api/exams/{number}/readings", json={"findings": "Ada gumpalan", "impression": "Contoh"})
    assert [a["kind"] for a in pita.get(f"/api/exams/{number}/markers").json()["answer"]] == ["terang"]


def test_corrections_keep_the_old_reading(pita, dodi):
    number = pita.new_exam()
    for text in ("Bacaan pertama", "Bacaan kedua"):
        assert dodi.post(f"/api/exams/{number}/readings", json={"findings": text, "impression": text}).status_code == 201
    readings = pita.get(f"/api/exams/{number}").json()["readings"]
    assert [r["findings"] for r in readings] == ["Bacaan kedua", "Bacaan pertama"]
    assert "Bacaan sebelumnya (1)" in pita.get(f"/pemeriksaan/{number}").text


def test_empty_reading_is_refused(pita, dodi):
    url = f"/api/exams/{pita.new_exam()}/readings"
    assert dodi.post(url, json={"findings": "     ", "impression": "ada"}).status_code == 422


def test_list_can_be_filtered_and_paged(pita, dodi):
    numbers = [pita.new_exam() for _ in range(23)]
    dodi.post(f"/api/exams/{numbers[0]}/readings", json={"findings": "Ada", "impression": "Ada"})
    assert [e["id"] for e in pita.get("/api/exams", params={"page": 2}).json()] == numbers[2::-1]
    assert [e["id"] for e in pita.get("/api/exams", params={"status": "selesai"}).json()] == numbers[:1]
    page = pita.get("/pemeriksaan", params={"hal": 2, "status": "menunggu"}).text
    assert "Halaman 2 dari 2" in page and "22 pemeriksaan" in page
