"""Alur lengkap lewat peramban: pemeriksaan, bacaan, kartu, rujukan, lalu pencabutan."""
import re

import pytest
from conftest import ALAMAT
from playwright.sync_api import Page, expect


def buat_kartu(page: Page, masuk, nomor: str) -> str:
    masuk("petugas-melati", tujuan=f"/pemeriksaan/{nomor}/kartu")
    page.get_by_label("Berlaku selama").select_option("3")
    page.get_by_label(re.compile("setuju citra")).check()
    page.get_by_role("button", name="Buat kartu").click()
    expect(page.locator("#jadi .kode")).to_have_text(re.compile(r"^ECO(-[0-9A-Z]{4}){5}$"))
    return page.locator("#jadi .kode").inner_text()


def test_dari_pemeriksaan_sampai_persetujuan_dicabut(page: Page, masuk):
    masuk("petugas-melati", tujuan="/pemeriksaan/baru")
    page.get_by_role("radio").nth(5).check()
    page.get_by_label("Keterangan").fill("Uji alur <b>tebal</b>")
    page.get_by_role("button", name="Buat pemeriksaan").click()
    expect(page.get_by_role("heading", level=1)).to_have_text(re.compile(r"Pemeriksaan #\d+"))
    nomor = page.url.rsplit("/", 1)[1]
    expect(page.get_by_text("Uji alur <b>tebal</b>")).to_be_visible()
    expect(page.get_by_label("Letak lesi sebenarnya")).to_be_disabled()

    masuk("dokter-melati", tujuan=f"/pemeriksaan/{nomor}")
    page.get_by_label("Temuan").fill("Tidak tampak gumpalan.")
    page.get_by_label("Kesan").fill("Citra buatan dalam batas wajar.")
    page.get_by_role("button", name="Simpan bacaan").click()
    expect(page.get_by_text("Citra buatan dalam batas wajar.")).to_be_visible()
    expect(page.get_by_label("Letak lesi sebenarnya")).to_be_enabled()

    kode = buat_kartu(page, masuk, nomor)
    masuk("dokter-kenanga", tujuan="/pindai")
    page.get_by_label("Kode pada kartu").fill("ECO-0000-0000-0000-0000-0000")
    page.get_by_role("button", name="Buka pemeriksaan").click()
    expect(page.get_by_role("alert")).to_contain_text("tidak dikenal")
    page.get_by_label("Kode pada kartu").fill(kode.lower().replace("-", " "))
    page.get_by_role("button", name="Buka pemeriksaan").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Rujukan dari RS Karangan Melati")
    expect(page.get_by_text("Citra buatan dalam batas wajar.")).to_be_visible()
    expect(page.locator("output[name=posisi]")).to_have_text("Irisan 8 dari 16")
    rujukan = page.url

    masuk("petugas-melati", tujuan=f"/pemeriksaan/{nomor}")
    expect(page.get_by_text("RS Karangan Kenanga").first).to_be_visible()
    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name=re.compile("Cabut kartu")).click()
    expect(page.get_by_text("dicabut", exact=True)).to_be_visible()

    masuk("dokter-kenanga")
    page.goto(rujukan)
    expect(page.get_by_role("heading", level=1)).to_have_text("Sudah berakhir")


def test_kode_qr_terbaca_dari_layar(page: Page, masuk):
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    kode = buat_kartu(page, masuk, "4")
    gambar = page.locator(".kartu-pasien").screenshot()
    gambar = cv2.imdecode(numpy.frombuffer(gambar, numpy.uint8), cv2.IMREAD_GRAYSCALE)
    # OpenCV gagal membaca sekitar 1% QR pada satu ukuran. Kamera pun melihat banyak bingkai, jadi dicoba beberapa.
    pembaca = (cv2.QRCodeDetector(), cv2.QRCodeDetectorAruco())
    terbaca = {p.detectAndDecode(cv2.resize(gambar, None, fx=k, fy=k))[0] for p in pembaca for k in (1, 1.5, 2, 3)}
    assert terbaca - {""} == {kode}


def test_kartu_bisa_dicetak_tanpa_sisa_halaman(page: Page, masuk):
    buat_kartu(page, masuk, "4")
    page.emulate_media(media="print")
    expect(page.locator(".kartu-pasien")).to_be_visible()
    for hilang in (".samping", ".peringatan", "#jadi .deret", "h1"):
        expect(page.locator(hilang).first).to_be_hidden()


def test_akun_baru_wajib_mengganti_kata_sandi(page: Page, masuk):
    masuk("demo-admin", tujuan="/kelola/pengguna")
    page.get_by_label("Nama pengguna").fill("uji-baru")
    page.get_by_label("Nama lengkap").fill("Orang Karangan")
    page.get_by_role("button", name="Tambah pengguna").click()
    expect(page.locator("#sandi code")).not_to_be_empty()
    sementara = page.locator("#sandi code").inner_text()

    masuk("uji-baru", sementara, "/pemeriksaan")
    expect(page).to_have_url(f"{ALAMAT}/akun")
    page.get_by_label("Kata sandi lama").fill(sementara)
    page.get_by_label("Kata sandi baru").fill("kata-sandi-uji-alur")
    page.get_by_role("button", name="Ganti kata sandi").click()
    expect(page.get_by_role("link", name="Buat pemeriksaan")).to_be_visible()

    masuk("demo-admin", tujuan="/kelola/pengguna")
    kotak = page.get_by_role("listitem").filter(has_text="uji-baru")
    kotak.get_by_label("Aktif").uncheck()
    with page.expect_navigation():  # halaman dimuat ulang setelah tersimpan
        kotak.get_by_role("button", name="Simpan").click()
    page.get_by_role("button", name="Keluar").click()
    page.wait_for_url("**/masuk")  # halaman pengguna juga punya isian "Nama pengguna"
    page.get_by_label("Nama pengguna").fill("uji-baru")
    page.get_by_label("Kata sandi").fill("kata-sandi-uji-alur")
    page.get_by_role("button", name="Masuk").click()
    expect(page.get_by_role("alert")).to_contain_text("salah")


@pytest.mark.parametrize("lebar", [360, 768, 1280])
def test_tidak_ada_yang_keluar_layar(page: Page, masuk, lebar: int):
    page.set_viewport_size({"width": lebar, "height": 800})
    halaman = {
        "petugas-melati": ("/", "/pemeriksaan", "/pemeriksaan/baru", "/pemeriksaan/1", "/pemeriksaan/1/kartu", "/pindai",
                           "/rujukan", "/rujukan/3", "/akun", "/bantuan", "/tidak-ada"),
        "demo-admin": ("/", "/kelola/rs", "/kelola/pengguna", "/kelola/audit"),
    }
    for akun, daftar in halaman.items():
        masuk(akun)
        for jalur in daftar:
            page.goto(ALAMAT + jalur)
            assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, jalur
    if lebar < 960:
        page.get_by_role("button", name="Menu").click()
        page.get_by_role("navigation").get_by_role("link", name="Bantuan").click()
        expect(page.get_by_role("heading", level=1)).to_have_text("Bantuan")


def test_masuk_dengan_papan_ketik_saja(page: Page, masuk):
    from conftest import SANDI
    page.goto(f"{ALAMAT}/masuk")
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Lompat ke isi")).to_be_focused()
    page.keyboard.press("Tab")
    page.keyboard.type("dokter-melati")
    page.keyboard.press("Tab")
    page.keyboard.type(SANDI)
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", level=1)).to_contain_text("Halo")


def test_kamera_mengisi_kode_lalu_mengirimnya(page: Page, masuk):
    """Pembaca QR dan kameranya diganti tiruan, karena peramban uji tidak punya keduanya."""
    kode = buat_kartu(page, masuk, "4")
    masuk("dokter-kenanga")
    page.add_init_script("""
        window.BarcodeDetector = class {
            static async getSupportedFormats() { return ["qr_code"]; }
            async detect() { return [{ rawValue: "KODE" }]; }
        };
        navigator.mediaDevices.getUserMedia = async () => {
            const kanvas = document.createElement("canvas");
            const pena = kanvas.getContext("2d");
            setInterval(() => pena.fillRect(0, 0, 9, 9), 50);
            return kanvas.captureStream(5);
        };
    """.replace("KODE", kode))
    page.goto(f"{ALAMAT}/pindai")
    page.get_by_role("button", name="Pakai kamera").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Rujukan dari RS Karangan Melati")
