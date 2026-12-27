from pathlib import Path

import pytest

from app.imaging import build, mark
from app.imaging.marker import Finding
from evaluasi.__main__ import semua_tabel
from evaluasi.ukuran import Nilai, cocok, nilai, wilson

DOKUMEN = Path(__file__).resolve().parents[1] / "docs" / "PENANDA.md"


def test_tables_in_the_docs_are_current():
    isi = DOKUMEN.read_text(encoding="utf-8")
    for tabel in semua_tabel():
        assert tabel in isi, "docs/PENANDA.md sudah usang. Jalankan: python -m evaluasi"


def temuan(lesi, geser=0.0, **ubah):
    z, y, x = lesi.center
    isi = {"kind": lesi.kind, "box": lesi.box, "slices": (3, 5), "center": (z, y, x + geser), "voxels": 9, "hu": 0.0,
           "contrast": 0.0}
    return Finding(**{**isi, **ubah})


def test_what_counts_as_found():
    phantom = build("kepala", 1)
    (lesi,) = phantom.lesions
    assert cocok(temuan(lesi), lesi)
    assert cocok(temuan(lesi, lesi.radius_px), lesi)
    assert not cocok(temuan(lesi, lesi.radius_px + 3), lesi)
    assert not cocok(temuan(lesi, kind="gelap"), lesi)


def test_false_boxes_are_counted_per_slice():
    phantom = build("kepala", 1)
    (lesi,) = phantom.lesions
    hasil = nilai(phantom, [temuan(lesi), temuan(lesi, 60), temuan(lesi, -60, slices=(2, 2))])
    assert (hasil.irisan, hasil.kotak_palsu, hasil.tanpa_lesi) == (16, 4, 0)
    assert hasil.ketemu(lambda *_: True) == (1, 1)
    dua = hasil + nilai(phantom, [])
    assert (dua.irisan, dua.kotak_palsu, dua.ketemu(lambda *_: True)) == (32, 4, (1, 2))


def test_wilson_interval():
    assert wilson(0, 0) == (0, 1)
    assert wilson(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-4)
    bawah, atas = wilson(10, 10)
    assert bawah == pytest.approx(0.7225, abs=1e-4) and atas == pytest.approx(1)


def test_marker_beats_doing_nothing_but_is_not_perfect():
    """Bila suatu saat hasilnya sempurna, kemungkinan besar pengujiannya yang bocor."""
    total = sum((nilai(p, mark(p.volume, "kepala")) for p in (build("kepala", n) for n in range(6001, 6061))), Nilai())
    kena, jumlah = total.ketemu(lambda *_: True)
    assert 0.5 < kena / jumlah < 1 and 0 < total.kotak_palsu / total.irisan < 0.5
