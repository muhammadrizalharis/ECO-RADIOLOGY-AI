"""Pembuat citra buatan yang menyerupai irisan CT.

Phantom ditentukan oleh bagian tubuh dan nomornya saja. Nomor yang sama selalu memberi citra yang sama,
jadi basis data cukup menyimpan nomornya. Letak lesinya diketahui karena kita sendiri yang menaruhnya.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import abdomen, head
from .shapes import Canvas, Lesion, blur

NOISE = 8.0  # simpangan baku derau, dalam HU
MAX_NUMBER = 9999


@dataclass(frozen=True)
class Anatomy:
    code: int
    name: str
    pixel_mm: float
    slice_mm: float
    window: tuple[int, int]  # pusat dan lebar jendela bawaan
    draw: object


ANATOMIES = {
    "kepala": Anatomy(1, "CT kepala (buatan)", 1.2, 8.0, (40, 90), head.draw),
    "abdomen": Anatomy(2, "CT abdomen (buatan)", 2.0, 10.0, (40, 350), abdomen.draw),
}


@dataclass(frozen=True)
class Phantom:
    anatomy: Anatomy
    volume: np.ndarray  # int16, urutan (irisan, baris, kolom), satuan HU
    lesions: tuple[Lesion, ...]


@lru_cache(maxsize=24)
def build(anatomy: str, number: int, noise: float = NOISE) -> Phantom:
    chosen = ANATOMIES[anatomy]
    rng = np.random.default_rng([chosen.code, number])
    canvas = Canvas()
    lesions = tuple(chosen.draw(canvas, rng))
    # Kabur sedikit supaya batasnya tidak setajam gambar, seperti efek volume parsial pada CT.
    volume = blur(canvas.hu) + rng.normal(0, noise, canvas.hu.shape).astype(np.float32)
    volume = np.clip(np.rint(volume), -1024, 3071).astype(np.int16)
    volume.flags.writeable = False
    return Phantom(chosen, volume, lesions)
