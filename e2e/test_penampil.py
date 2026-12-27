"""Penampil citra: papan ketik, tetikus, sentuhan, dan kebenaran ukurannya."""
import re

import pytest
from playwright.sync_api import Page, expect


@pytest.fixture
def penampil(page: Page, masuk):
    masuk("dokter-melati", tujuan="/pemeriksaan/1")
    expect(page.locator("output[name=posisi]")).to_have_text("Irisan 8 dari 16")
    page.locator("canvas").scroll_into_view_if_needed()
    return page


def nilai(page: Page, nama: str) -> float:
    return float(page.locator(f".penampil [name={nama}]").input_value())


def cahaya(page: Page) -> float:
    """Rata-rata terang kanvas, untuk memastikan gambarnya sungguh berubah."""
    return page.evaluate("""() => {
        const k = document.querySelector("canvas");
        const d = k.getContext("2d").getImageData(0, 0, k.width, k.height).data;
        let jumlah = 0;
        for (let i = 0; i < d.length; i += 4) jumlah += d[i];
        return jumlah / (d.length / 4);
    }""")


def test_papan_ketik(penampil: Page):
    penampil.locator("canvas").focus()
    penampil.keyboard.press("ArrowDown")
    expect(penampil.locator("output[name=posisi]")).to_have_text("Irisan 9 dari 16")
    for _ in range(20):
        penampil.keyboard.press("ArrowDown")
    expect(penampil.locator("output[name=posisi]")).to_have_text("Irisan 16 dari 16")
    level, terang = nilai(penampil, "level"), cahaya(penampil)
    for _ in range(10):
        penampil.keyboard.press("ArrowLeft")
    assert nilai(penampil, "level") == level - 50 and cahaya(penampil) > terang
    penampil.keyboard.press("+")
    assert nilai(penampil, "zoom") == 1.5
    penampil.keyboard.press("0")
    assert (nilai(penampil, "irisan"), nilai(penampil, "level"), nilai(penampil, "zoom")) == (8, level, 1)


def test_mengukur_dengan_papan_ketik(penampil: Page):
    """Phantom perut memakai piksel 2 mm dan kepala 1,2 mm. Tiga puluh piksel ke kanan harus pas."""
    mm = float(penampil.locator(".penampil").get_attribute("data-piksel"))
    penampil.locator("canvas").focus()
    for tombol in ("u", "Enter", *["Shift+ArrowRight"] * 3, "Enter"):
        penampil.keyboard.press(tombol)
    expect(penampil.locator("output[name=jarak]")).to_have_text(f"Jarak {30 * mm:.1f} mm".replace(".", ","))


def test_mengukur_dengan_tetikus_tidak_terpengaruh_perbesaran(penampil: Page):
    mm = float(penampil.locator(".penampil").get_attribute("data-piksel"))
    penampil.get_by_label("Ukur jarak").check()
    for zoom in ("1", "3"):
        penampil.locator("[name=zoom]").fill(zoom)
        kotak = penampil.locator("canvas").bounding_box()
        tengah = kotak["x"] + kotak["width"] / 2, kotak["y"] + kotak["height"] / 2
        penampil.mouse.move(*tengah)
        penampil.mouse.down()
        penampil.mouse.move(tengah[0] + 90, tengah[1], steps=4)
        penampil.mouse.up()
        tampil = penampil.locator("output[name=jarak]").inner_text()
        terbaca = float(re.search(r"[\d,]+", tampil)[0].replace(",", "."))
        assert terbaca == pytest.approx(90 / kotak["width"] * 192 * mm / float(zoom), rel=0.02)


def test_tetikus_mengatur_irisan_dan_jendela(penampil: Page):
    penampil.locator("canvas").hover()
    penampil.mouse.wheel(0, 100)
    expect(penampil.locator("output[name=posisi]")).to_have_text("Irisan 9 dari 16")
    penampil.get_by_label("Atur jendela").check()
    window, level = nilai(penampil, "window"), nilai(penampil, "level")
    kotak = penampil.locator("canvas").bounding_box()
    x, y = kotak["x"] + 200, kotak["y"] + 300
    penampil.mouse.move(x, y)
    penampil.mouse.down()
    penampil.mouse.move(x + 50, y + 30)
    penampil.mouse.up()
    assert (nilai(penampil, "window"), nilai(penampil, "level")) == (window + 100, level - 30)
    penampil.get_by_role("button", name="Tulang").click()
    assert (nilai(penampil, "window"), nilai(penampil, "level")) == (1800, 500)


def test_sentuhan(penampil: Page):
    """Satu jari mengganti irisan, dua jari memperbesar."""
    cdp = penampil.context.new_cdp_session(penampil)
    cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 2})
    kotak = penampil.locator("canvas").bounding_box()
    x, y = kotak["x"] + kotak["width"] / 2, kotak["y"] + kotak["height"] / 2

    def sentuh(jenis, *titik):
        cdp.send("Input.dispatchTouchEvent", {
            "type": jenis, "touchPoints": [{"x": a, "y": b, "id": i} for i, (a, b) in enumerate(titik)]})

    sentuh("touchStart", (x, y))
    for jarak in range(10, 71, 10):
        sentuh("touchMove", (x, y + jarak))
    sentuh("touchEnd")
    expect(penampil.locator("output[name=posisi]")).to_have_text("Irisan 13 dari 16")
    sentuh("touchStart", (x - 30, y), (x + 30, y))
    for lebar in (45, 60):
        sentuh("touchMove", (x - lebar, y), (x + lebar, y))
    sentuh("touchEnd")
    assert nilai(penampil, "zoom") == pytest.approx(2, abs=0.06)


def test_penanda_baru_diminta_saat_dicentang(penampil: Page):
    diminta = []
    penampil.on("request", lambda r: r.url.endswith("/markers") and diminta.append(r.url))
    sebelum = cahaya(penampil)
    assert diminta == []
    with penampil.expect_response("**/markers") as jawaban:
        penampil.get_by_label("Penanda bantu").check()
    temuan = jawaban.value.json()["findings"]
    assert temuan, "pemeriksaan contoh nomor 1 seharusnya punya tanda"
    penampil.locator("[name=irisan]").fill(str(temuan[0]["slices"][0] + 1))
    dengan = cahaya(penampil)
    penampil.get_by_label("Penanda bantu").uncheck()
    assert cahaya(penampil) != dengan and sebelum > 0
    penampil.get_by_label("Penanda bantu").check()
    assert len(diminta) == 1
