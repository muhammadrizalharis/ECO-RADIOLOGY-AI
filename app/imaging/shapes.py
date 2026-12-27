"""Kanvas tiga dimensi untuk menyusun phantom dari elips."""
from dataclasses import dataclass

import numpy as np

SIZE, SLICES = 192, 16
AIR = -1000


@dataclass(frozen=True)
class Ellipsoid:
    """Pusat dan jari-jari (x, y, z) dalam satuan kanvas: tepi kanvas ada di -1 dan 1."""

    center: tuple[float, float, float]
    radii: tuple[float, float, float]
    angle: float = 0.0  # putaran pada bidang irisan, dalam radian

    def distance(self, x, y, z):
        """Kuadrat jarak ternormalisasi: 1 tepat di permukaan, kurang dari 1 di dalam."""
        dx, dy, dz = x - self.center[0], y - self.center[1], z - self.center[2]
        cos, sin = np.cos(self.angle), np.sin(self.angle)
        a, b, c = self.radii
        return ((dx * cos + dy * sin) / a) ** 2 + ((dy * cos - dx * sin) / b) ** 2 + (dz / c) ** 2


@dataclass(frozen=True)
class Lesion:
    """Lesi buatan. Letaknya diketahui, jadi hasil penanda bisa dinilai."""

    kind: str  # "terang" atau "gelap" dibanding jaringan di sekitarnya
    shape: Ellipsoid
    hu: float
    contrast: float  # selisih HU terhadap jaringan di sekitarnya, sebelum diberi derau

    @property
    def center(self) -> tuple[float, float, float]:
        """Letak pusat (z, y, x) dalam indeks piksel."""
        x, y, z = self.shape.center
        return (z + 1) / 2 * SLICES - 0.5, (y + 1) / 2 * SIZE - 0.5, (x + 1) / 2 * SIZE - 0.5

    @property
    def radius_px(self) -> float:
        return max(self.shape.radii[:2]) * SIZE / 2

    @property
    def depth(self) -> float:
        """Setengah tebal lesi, dalam jumlah irisan."""
        return self.shape.radii[2] * SLICES / 2

    @property
    def box(self) -> tuple[int, int, int, int]:
        """Kotak pembatas (kiri, atas, kanan, bawah), sedikit longgar bila lesinya diputar."""
        _, y, x = self.center
        r = self.radius_px
        return round(x - r), round(y - r), round(x + r), round(y + r)

    @property
    def slices(self) -> tuple[int, int]:
        z = self.center[0]
        return max(round(z - self.depth), 0), min(round(z + self.depth), SLICES - 1)


class Canvas:
    def __init__(self):
        self.hu = np.full((SLICES, SIZE, SIZE), AIR, dtype=np.float32)
        pixel = (np.arange(SIZE, dtype=np.float32) + 0.5) / SIZE * 2 - 1
        layer = (np.arange(SLICES, dtype=np.float32) + 0.5) / SLICES * 2 - 1
        self.z, self.y, self.x = np.meshgrid(layer, pixel, pixel, indexing="ij", sparse=True)

    def inside(self, shape: Ellipsoid) -> np.ndarray:
        return shape.distance(self.x, self.y, self.z) <= 1

    def fill(self, shape: Ellipsoid, hu: float, within: np.ndarray | None = None) -> None:
        mask = self.inside(shape)
        self.hu[mask if within is None else mask & within] = hu


def blur(volume: np.ndarray, radius: int = 1) -> np.ndarray:
    """Rata-rata kotak pada bidang irisan. Tepi citra diulang."""
    width = 2 * radius + 1
    for axis in (1, 2):
        pad = [(radius, radius) if a == axis else (0, 0) for a in range(3)]
        padded = np.moveaxis(np.pad(volume, pad, mode="edge"), axis, 0)
        length = volume.shape[axis]
        volume = np.moveaxis(sum(padded[i:i + length] for i in range(width)) / width, 0, axis)
    return volume
