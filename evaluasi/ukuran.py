"""Mencocokkan temuan penanda dengan letak lesi yang diketahui, lalu menghitung mutunya."""
from dataclasses import dataclass, field, fields
from math import sqrt

from app.imaging.marker import Finding
from app.imaging.phantom import Phantom
from app.imaging.shapes import SLICES, Lesion

TOLERANSI_PX, TOLERANSI_IRISAN = 2, 1


def cocok(temuan: Finding, lesi: Lesion) -> bool:
    """Jenisnya sama dan pusat temuan berada di dalam lesi, dengan sedikit kelonggaran."""
    dz, dy, dx = (a - b for a, b in zip(temuan.center, lesi.center))
    dalam_irisan = (dy * dy + dx * dx) <= (lesi.radius_px + TOLERANSI_PX) ** 2
    return temuan.kind == lesi.kind and dalam_irisan and abs(dz) <= lesi.depth + TOLERANSI_IRISAN


def wilson(kena: int, jumlah: int, z: float = 1.96) -> tuple[float, float]:
    """Selang kepercayaan 95% untuk sebuah proporsi. Tetap masuk akal saat hasilnya 0% atau 100%."""
    if not jumlah:
        return 0.0, 1.0
    p, n = kena / jumlah, jumlah
    tengah, lebar = p + z * z / (2 * n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (tengah - lebar) / (1 + z * z / n)), min(1.0, (tengah + lebar) / (1 + z * z / n))


@dataclass
class Nilai:
    """Hasil dari satu phantom, atau gabungan dari banyak phantom."""

    irisan: int = 0
    kotak_palsu: int = 0  # satu temuan yang membentang tiga irisan dihitung tiga kotak
    tanpa_lesi: int = 0
    tanpa_lesi_bersih: int = 0  # phantom tanpa lesi yang memang tidak diberi tanda apa pun
    lesi: list[tuple[str, float, float, bool]] = field(default_factory=list)  # jenis, jari-jari mm, kontras, ketemu

    def __add__(self, lain: "Nilai") -> "Nilai":
        return Nilai(*(getattr(self, f.name) + getattr(lain, f.name) for f in fields(self)))

    def ketemu(self, pilih) -> tuple[int, int]:
        """(yang ketemu, seluruhnya) untuk lesi yang memenuhi `pilih(jenis, jari_jari_mm, kontras)`."""
        dipilih = [kena for *ciri, kena in self.lesi if pilih(*ciri)]
        return sum(dipilih), len(dipilih)


def nilai(phantom: Phantom, temuan: list[Finding]) -> Nilai:
    palsu = [t for t in temuan if not any(cocok(t, lesi) for lesi in phantom.lesions)]
    kosong = not phantom.lesions
    return Nilai(
        SLICES, sum(t.slices[1] - t.slices[0] + 1 for t in palsu), kosong, kosong and not temuan,
        [(lesi.kind, lesi.radius_px * phantom.anatomy.pixel_mm, lesi.contrast, any(cocok(t, lesi) for t in temuan))
         for lesi in phantom.lesions],
    )
