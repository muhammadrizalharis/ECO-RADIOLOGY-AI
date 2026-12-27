"""Komponen terhubung pada citra tiga dimensi, tanpa SciPy."""
import numpy as np


def components(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Kelompokkan piksel yang bersentuhan sisi (6 tetangga).

    Mengembalikan indeks datar semua piksel di dalam `mask`, nomor kelompok tiap piksel, dan ukuran tiap
    kelompok. Cara kerjanya: setiap piksel menunjuk ke dirinya sendiri, lalu tiap pasangan tetangga
    disatukan ke nomor yang lebih kecil sampai tidak ada lagi yang berubah.
    """
    index = np.flatnonzero(mask)
    order = np.zeros(mask.size, dtype=np.int64)
    order[index] = np.arange(index.size)
    order = order.reshape(mask.shape)
    left, right = [], []
    for axis in range(mask.ndim):
        first = tuple(slice(None, -1) if a == axis else slice(None) for a in range(mask.ndim))
        second = tuple(slice(1, None) if a == axis else slice(None) for a in range(mask.ndim))
        touching = mask[first] & mask[second]
        left.append(order[first][touching])
        right.append(order[second][touching])
    a, b = np.concatenate(left), np.concatenate(right)

    parent = np.arange(index.size)
    while a.size:
        root_a, root_b = parent[a], parent[b]
        apart = root_a != root_b
        a, b, root_a, root_b = a[apart], b[apart], root_a[apart], root_b[apart]
        np.minimum.at(parent, np.maximum(root_a, root_b), np.minimum(root_a, root_b))
        while not np.array_equal(parent, parent[parent]):
            parent = parent[parent]
    _, group, count = np.unique(parent, return_inverse=True, return_counts=True)
    return index, group, count
