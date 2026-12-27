"""Isi penampil: citra mentah, hasil penanda, dan letak lesi yang sebenarnya."""
import threading
from functools import lru_cache

from ..imaging import build, mark
from ..imaging.png import preview as png
from ..models import Exam

# Menghitung citra butuh puluhan MB. Yang lain menunggu, supaya banyak permintaan sekaligus tidak menghabiskan memori.
_SLOTS = threading.BoundedSemaphore(2)


def volume_bytes(exam: Exam) -> bytes:
    """Semua irisan sebagai int16 little-endian, urut irisan, baris, lalu kolom."""
    with _SLOTS:
        return build(exam.anatomy, exam.phantom).volume.astype("<i2").tobytes()


@lru_cache(maxsize=256)
def _preview(anatomy: str, number: int) -> bytes:
    return png(build(anatomy, number))


def preview(anatomy: str, number: int) -> bytes:
    with _SLOTS:
        return _preview(anatomy, number)


@lru_cache(maxsize=256)
def _findings(anatomy: str, number: int) -> list[dict]:
    found = mark(build(anatomy, number).volume, anatomy)
    return [{"kind": f.kind, "box": f.box, "slices": f.slices, "hu": f.hu, "contrast": f.contrast} for f in found]


def markers(exam: Exam, with_answer: bool) -> dict:
    """Kunci jawaban baru dibuka setelah ada bacaan, supaya dokter menilai citranya lebih dulu."""
    with _SLOTS:
        findings = _findings(exam.anatomy, exam.phantom)
        lesions = build(exam.anatomy, exam.phantom).lesions
    answer = [{"kind": lesion.kind, "box": lesion.box, "slices": lesion.slices} for lesion in lesions]
    return {"findings": findings, "answer": answer if with_answer else None}
