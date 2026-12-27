"""Penanda bantu: ambang batas dan komponen terhubung. Ini bukan pembelajaran mesin.

Penanda mencari gumpalan yang lebih terang atau lebih gelap daripada jaringan lunak di sekelilingnya.
Ia hanya diuji pada phantom di aplikasi ini. Mutunya, termasuk yang jelek, ada di docs/PENANDA.md.
"""
from dataclasses import dataclass

import numpy as np

from .components import components
from .shapes import blur

MARGIN = 4  # lebar cincin pembanding di sekeliling gumpalan, dalam piksel
MAX_DEPTH = 8  # yang menembus lebih banyak irisan adalah organ atau pembuluh, bukan gumpalan


@dataclass(frozen=True)
class Rule:
    kind: str
    blur: int  # jari-jari pengaburan; kontras rendah butuh lebih kabur supaya deraunya kalah
    low: float  # rentang HU gumpalan setelah dikaburkan
    high: float
    contrast: float  # selisih minimum terhadap sekelilingnya
    around: tuple[float, float]  # sekelilingnya harus jaringan lunak dalam rentang ini
    volume: tuple[int, int]  # jumlah piksel terkecil dan terbesar
    solid: float  # bagian kotak pembatas yang terisi; kulit tipis tersaring di sini
    peel: int = 0  # tepi yang dikupas dulu, supaya gumpalan lepas dari batas organ yang menempel


RULES = {
    "kepala": (
        Rule("terang", 1, 46, 90, 11, (20, 60), (12, 9000), 0.2),
        Rule("gelap", 2, 10, 27, 5, (26, 45), (40, 9000), 0.2, peel=2),
    ),
    "abdomen": (
        Rule("terang", 1, 85, 2000, 45, (0, 75), (4, 700), 0.3),
        Rule("gelap", 2, 0, 48, 8, (45, 70), (12, 9000), 0.2, peel=2),
    ),
}


@dataclass(frozen=True)
class Finding:
    kind: str
    box: tuple[int, int, int, int]  # kiri, atas, kanan, bawah; tepi kanan dan bawah ikut terhitung
    slices: tuple[int, int]  # irisan pertama dan terakhir, mulai dari 0
    center: tuple[float, float, float]  # (z, y, x)
    voxels: int
    hu: float
    contrast: float


def _surroundings(smooth: np.ndarray, points: np.ndarray, low: np.ndarray, high: np.ndarray, peel: int) -> float:
    """Median HU pada cincin di sekeliling gumpalan, di irisan yang sama."""
    room = MARGIN + peel + 1
    start = np.maximum(low - [0, room, room], 0)
    stop = high + [1, room + 1, room + 1]
    crop = smooth[tuple(slice(a, b) for a, b in zip(start, stop))]
    body = np.zeros(crop.shape, dtype=bool)
    body[tuple((points - start).T)] = True
    near = _grow(body, peel + 1)  # satu piksel di tepi dilewati karena nilainya campuran
    return float(np.median(crop[_grow(near, MARGIN) & ~near]))


def _grow(mask: np.ndarray, steps: int) -> np.ndarray:
    for _ in range(steps):
        grown = mask.copy()
        grown[:, 1:] |= mask[:, :-1]
        grown[:, :-1] |= mask[:, 1:]
        grown[:, :, 1:] |= mask[:, :, :-1]
        grown[:, :, :-1] |= mask[:, :, 1:]
        mask = grown
    return mask


def _examine(smooth: np.ndarray, points: np.ndarray, rule: Rule) -> Finding | None:
    low, high = points.min(axis=0), points.max(axis=0)
    if high[0] - low[0] >= MAX_DEPTH or len(points) / np.prod(high - low + 1) < rule.solid:
        return None
    around = _surroundings(smooth, points, low, high, rule.peel)
    hu = float(smooth[tuple(points.T)].mean())
    contrast = hu - around if rule.kind == "terang" else around - hu
    if contrast < rule.contrast or not rule.around[0] <= around <= rule.around[1]:
        return None
    (first, top, left), (last, bottom, right) = low - [0, rule.peel, rule.peel], high + [0, rule.peel, rule.peel]
    return Finding(
        rule.kind, (int(left), int(top), int(right), int(bottom)), (int(first), int(last)),
        tuple(float(v) for v in points.mean(axis=0)), len(points), round(hu, 1), round(contrast, 1),
    )


def mark(volume: np.ndarray, anatomy: str) -> list[Finding]:
    """Cari gumpalan mencurigakan, diurutkan dari yang paling besar."""
    found = []
    for rule in RULES[anatomy]:
        smooth = blur(volume.astype(np.float32), rule.blur)
        outside = (smooth < rule.low) | (smooth > rule.high)
        index, group, count = components(~_grow(outside, rule.peel))
        for number in np.flatnonzero((count >= rule.volume[0]) & (count <= rule.volume[1])):
            points = np.stack(np.unravel_index(index[group == number], volume.shape), axis=1)
            if finding := _examine(smooth, points, rule):
                found.append(finding)
    return sorted(found, key=lambda f: -f.voxels)
