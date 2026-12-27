"""Ukur mutu penanda bantu pada phantom yang letak lesinya diketahui.

    python -m evaluasi                        tabel di docs/PENANDA.md
    python -m evaluasi --mulai 1 --banyak 50  rentang nomor lain, misalnya untuk mencoba ambang baru
    python -m evaluasi --mulai 1 --salah      sebutkan phantom yang lesinya terlewat atau salah ditandai

Ambang di app/imaging/marker.py dipilih dengan melihat phantom nomor 1 sampai 400. Tabelnya memakai nomor
5001 ke atas, supaya angkanya tidak menilai citra yang ikut dipakai menyetel.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from app.imaging import ANATOMIES, build, mark
from app.imaging.phantom import NOISE

from .ukuran import Nilai, nilai, wilson

MULAI, BANYAK, BANYAK_DERAU = 5001, 300, 60
TAK_TERBATAS = float("inf")
UKURAN = {"< 8 mm": (0, 8), "8–15 mm": (8, 15), "≥ 15 mm": (15, TAK_TERBATAS)}
KONTRAS = {"< 10 HU": (0, 10), "10–20 HU": (10, 20), "≥ 20 HU": (20, TAK_TERBATAS)}


def satu(bagian: str, derau: float, nomor: int) -> Nilai:
    phantom = build(bagian, nomor, derau)
    return nilai(phantom, mark(phantom.volume, bagian))


def jalankan(pekerja, bagian: str, mulai: int, banyak: int, derau: float = NOISE) -> Nilai:
    return sum(pekerja.map(partial(satu, bagian, derau), range(mulai, mulai + banyak), chunksize=10), Nilai())


def susun(kepala: list[str], isi: list[list]) -> str:
    return "\n".join("| " + " | ".join(map(str, baris)) + " |" for baris in [kepala, ["---"] * len(kepala), *isi])


def tabel_lesi(hasil: dict[str, Nilai], judul: str, kelompok: dict, ciri: int) -> str:
    """Sensitivitas per kelompok. `ciri` 0 berarti menurut jari-jari, 1 menurut kontras."""
    isi = []
    for bagian, n in hasil.items():
        for jenis in ("terang", "gelap"):
            for nama, (dari, sampai) in kelompok.items():
                kena, jumlah = n.ketemu(lambda j, *angka: j == jenis and dari <= angka[ciri] < sampai)
                if jumlah:
                    bawah, atas = wilson(kena, jumlah)
                    isi.append([bagian, jenis, nama, f"{kena} dari {jumlah}", f"{kena / jumlah:.0%}",
                                f"{bawah:.0%}–{atas:.0%}"])
    return susun(["Bagian", "Lesi", judul, "Ketemu", "Sensitivitas", "Selang 95%"], isi)


def tabel_palsu(hasil: dict[str, Nilai]) -> str:
    return susun(
        ["Bagian", "Irisan", "Kotak palsu", "Kotak palsu per irisan", "Phantom tanpa lesi yang bersih"],
        [[bagian, n.irisan, n.kotak_palsu, f"{n.kotak_palsu / n.irisan:.2f}",
          f"{n.tanpa_lesi_bersih} dari {n.tanpa_lesi}"] for bagian, n in hasil.items()],
    )


def tabel_derau(pekerja) -> str:
    isi = []
    for bagian in ANATOMIES:
        for derau in (4.0, NOISE, 12.0, 16.0):
            n = jalankan(pekerja, bagian, MULAI, BANYAK_DERAU, derau)
            ketemu = [n.ketemu(lambda j, *_: j == jenis) for jenis in ("terang", "gelap")]
            isi.append([bagian, f"{derau:.0f} HU", *(f"{kena} dari {jumlah}" for kena, jumlah in ketemu),
                        f"{n.kotak_palsu / n.irisan:.2f}"])
    return susun(["Bagian", "Derau", "Terang ketemu", "Gelap ketemu", "Kotak palsu per irisan"], isi)


def semua_tabel(mulai: int = MULAI, banyak: int = BANYAK) -> list[str]:
    with ProcessPoolExecutor() as pekerja:
        hasil = {bagian: jalankan(pekerja, bagian, mulai, banyak) for bagian in ANATOMIES}
        return [tabel_lesi(hasil, "Jari-jari", UKURAN, 0), tabel_lesi(hasil, "Kontras", KONTRAS, 1),
                tabel_palsu(hasil), tabel_derau(pekerja)]


def sebut_yang_salah(mulai: int, banyak: int) -> None:
    for bagian in ANATOMIES:
        for nomor in range(mulai, mulai + banyak):
            n = satu(bagian, NOISE, nomor)
            terlewat = [f"{jenis} {mm:.0f} mm, kontras {kontras:.0f} HU" for jenis, mm, kontras, kena in n.lesi if not kena]
            if terlewat or n.kotak_palsu:
                print(f"{bagian} {nomor}: terlewat {'; '.join(terlewat) or '-'}, kotak palsu {n.kotak_palsu}")


def main() -> None:
    p = argparse.ArgumentParser(description="Mutu penanda bantu pada phantom")
    p.add_argument("--mulai", type=int, default=MULAI)
    p.add_argument("--banyak", type=int, default=BANYAK)
    p.add_argument("--salah", action="store_true", help="daftar phantom yang bermasalah")
    a = p.parse_args()
    if a.salah:
        sebut_yang_salah(a.mulai, a.banyak)
    else:
        print(*semua_tabel(a.mulai, a.banyak), sep="\n\n")


if __name__ == "__main__":
    main()
