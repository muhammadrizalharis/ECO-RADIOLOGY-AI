"""Alat bersama. ALAMAT dan SANDI diisi oleh scripts/uji-alur.sh; akunnya berasal dari contoh/isi_demo.py."""
import os

import pytest
from playwright.sync_api import Page

ALAMAT, SANDI = os.environ["ALAMAT"], os.environ["SANDI"]


@pytest.fixture(autouse=True)
def tanpa_kesalahan(page: Page):
    """Tidak boleh ada kesalahan JavaScript atau pelanggaran CSP di halaman mana pun."""
    kesalahan = []
    page.on("pageerror", lambda e: kesalahan.append(str(e)))
    page.on("console", lambda m: "Content Security Policy" in m.text and kesalahan.append(m.text))
    yield
    assert kesalahan == []


@pytest.fixture
def masuk(page: Page):
    def lakukan(pengguna: str, sandi: str = SANDI, tujuan: str = "/") -> None:
        page.context.clear_cookies()
        page.goto(f"{ALAMAT}/masuk")
        page.get_by_label("Nama pengguna").fill(pengguna)
        page.get_by_label("Kata sandi").fill(sandi)
        page.get_by_role("button", name="Masuk").click()
        page.wait_for_url(lambda alamat: not alamat.endswith("/masuk"))
        page.goto(ALAMAT + tujuan)
    return lakukan
