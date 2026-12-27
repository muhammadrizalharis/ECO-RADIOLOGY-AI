"""Contoh memakai API dari Python, tanpa pustaka tambahan.

    python contoh/klien.py dokter-melati daftar
    python contoh/klien.py petugas-melati kartu 1 --hari 3
    python contoh/klien.py dokter-kenanga buka ECO-XXXX-XXXX-XXXX-XXXX-XXXX --simpan irisan.pgm

Kata sandi ditanyakan saat dijalankan. Berkas PGM bisa dibuka hampir semua penampil gambar.
"""
import argparse
import array
import getpass
import json
import sys
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

UKURAN = 192


class GagalApi(Exception):
    pass


class Klien:
    def __init__(self, alamat: str = "http://localhost:8000"):
        self.alamat = alamat.rstrip("/")
        # Sesi disimpan di cookie, sama seperti peramban.
        self._buka = build_opener(HTTPCookieProcessor(CookieJar())).open

    def minta(self, metode: str, jalur: str, isi: dict | None = None) -> bytes:
        data = json.dumps(isi or {}).encode() if metode != "GET" else None
        kepala = {"Content-Type": "application/json", "X-Requested-With": "eco"}
        try:
            with self._buka(Request(f"{self.alamat}/api{jalur}", data, kepala, method=metode), timeout=15) as jawaban:
                return jawaban.read()
        except HTTPError as galat:
            raise GagalApi(json.loads(galat.read())["detail"]) from None

    def json(self, metode: str, jalur: str, isi: dict | None = None):
        return json.loads(self.minta(metode, jalur, isi))

    def masuk(self, pengguna: str, sandi: str) -> dict:
        return self.json("POST", "/auth/login", {"username": pengguna, "password": sandi})

    def buka(self, kode: str) -> tuple[dict, list[array.array]]:
        """Tukar kode kartu, lalu kembalikan data pemeriksaan dan semua irisannya dalam HU."""
        nomor = self.json("POST", "/referrals", {"code": kode})["id"]
        hu = array.array("h", self.minta("GET", f"/referrals/{nomor}/volume"))
        if sys.byteorder == "big":
            hu.byteswap()
        luas = UKURAN * UKURAN
        return self.json("GET", f"/referrals/{nomor}")["exam"], [hu[i:i + luas] for i in range(0, len(hu), luas)]


def pgm(irisan: array.array, level: int = 40, window: int = 350) -> bytes:
    """Gambar skala abu-abu dari satu irisan."""
    bawah = level - window / 2
    piksel = bytes(max(0, min(255, int((hu - bawah) / window * 255))) for hu in irisan)
    return f"P5 {UKURAN} {UKURAN} 255\n".encode() + piksel


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Klien ECO-RADIOLOGY")
    p.add_argument("pengguna")
    p.add_argument("--alamat", default="http://localhost:8000")
    perintah = p.add_subparsers(dest="perintah", required=True)
    perintah.add_parser("daftar", help="pemeriksaan terbaru di RS Anda")
    kartu = perintah.add_parser("kartu", help="buat kartu untuk sebuah pemeriksaan (petugas)")
    kartu.add_argument("nomor", type=int)
    kartu.add_argument("--hari", type=int, default=7)
    buka = perintah.add_parser("buka", help="buka pemeriksaan RS lain dengan kode kartu")
    buka.add_argument("kode")
    buka.add_argument("--simpan", help="simpan irisan tengah sebagai berkas PGM")
    a = p.parse_args(argv)

    klien = Klien(a.alamat)
    try:
        klien.masuk(a.pengguna, getpass.getpass("Kata sandi: "))
        if a.perintah == "daftar":
            for e in klien.json("GET", "/exams"):
                print(f"#{e['id']:<5} {e['anatomy']:<8} {e['patient_name']}")
        elif a.perintah == "kartu":
            print(klien.json("POST", f"/exams/{a.nomor}/consents", {"days": a.hari, "agreed": True})["code"])
        else:
            data, irisan = klien.buka(a.kode)
            print(f"{data['patient_name']}, {data['hospital']['name']}, {len(irisan)} irisan")
            for bacaan in data["readings"][:1]:
                print(f"Kesan: {bacaan['impression']}")
            if a.simpan:
                with open(a.simpan, "wb") as berkas:
                    berkas.write(pgm(irisan[len(irisan) // 2]))
    except (GagalApi, OSError) as galat:
        print(galat, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
