"""Pembuat kode QR untuk kartu pasien.

Isi kartu panjangnya selalu sama (28 huruf), jadi cukup satu ukuran: versi 2 (25 x 25 kotak) dengan
koreksi galat tingkat Q, yang masih terbaca walau sekitar seperempat kodenya rusak. Rujukan: ISO/IEC 18004.
"""
import numpy as np

SIZE, QUIET = 25, 4
DATA_BYTES, CHECK_BYTES = 22, 22
ALPHANUMERIC = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
MAX_LENGTH = 29
LEVEL_Q = 0b11
MASKS = (
    lambda r, c: (r + c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r + c) % 3,
    lambda r, c: (r // 2 + c // 3) % 2, lambda r, c: r * c % 2 + r * c % 3,
    lambda r, c: (r * c % 2 + r * c % 3) % 2, lambda r, c: ((r + c) % 2 + r * c % 3) % 2,
)


def _multiply(a: int, b: int) -> int:
    """Perkalian di GF(256) dengan polinom 0x11D."""
    product = 0
    while b:
        if b & 1:
            product ^= a
        a = a << 1 ^ (0x11D if a & 0x80 else 0)
        b >>= 1
    return product


def check_bytes(data: list[int], count: int = CHECK_BYTES) -> list[int]:
    """Kode Reed-Solomon: sisa pembagian data dengan polinom pembangkit."""
    generator, root = [1], 1
    for _ in range(count):
        shifted = [_multiply(g, root) for g in generator]
        generator = [a ^ b for a, b in zip(generator + [0], [0] + shifted)]
        root = _multiply(root, 2)
    rest = [0] * count
    for byte in data:
        factor = byte ^ rest[0]
        rest = [a ^ _multiply(g, factor) for a, g in zip(rest[1:] + [0], generator[1:])]
    return rest


def _bits(value: int, count: int) -> list[int]:
    return [value >> i & 1 for i in reversed(range(count))]


def _payload(text: str) -> list[int]:
    """Bit data dan koreksinya, dalam urutan penempatan."""
    if len(text) > MAX_LENGTH:
        raise ValueError("Teks terlalu panjang untuk kode QR ini")
    bits = _bits(0b0010, 4) + _bits(len(text), 9)
    values = [ALPHANUMERIC.index(letter) for letter in text]
    for i in range(0, len(values) - 1, 2):
        bits += _bits(values[i] * 45 + values[i + 1], 11)
    if len(values) % 2:
        bits += _bits(values[-1], 6)
    bits += [0] * min(4, DATA_BYTES * 8 - len(bits))
    bits += [0] * (-len(bits) % 8)
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    data += [(0xEC, 0x11)[i % 2] for i in range(DATA_BYTES - len(data))]
    return [bit for byte in data + check_bytes(data) for bit in _bits(byte, 8)]


def _fixed() -> tuple[np.ndarray, np.ndarray]:
    """Pola tetap (tiga mata, garis waktu, penyelaras) dan peta kotak yang tidak boleh dipakai data."""
    grid, used = np.zeros((SIZE, SIZE), dtype=int), np.zeros((SIZE, SIZE), dtype=bool)
    grid[6, ::2] = grid[::2, 6] = 1
    used[6, :] = used[:, 6] = True
    distance = np.maximum(*np.abs(np.indices((7, 7)) - 3))
    for row, col in ((0, 0), (0, SIZE - 7), (SIZE - 7, 0)):
        area = slice(max(row - 1, 0), row + 8), slice(max(col - 1, 0), col + 8)
        grid[area], used[area] = 0, True
        grid[row:row + 7, col:col + 7] = distance != 2
    grid[16:21, 16:21] = distance[1:6, 1:6] != 1
    used[16:21, 16:21] = True
    used[8, :9] = used[:9, 8] = used[8, -8:] = used[-8:, 8] = True
    return grid, used


def _place(grid: np.ndarray, used: np.ndarray, bits: list[int]) -> None:
    """Isi data berkelok-kelok, dua kolom sekali jalan, mulai dari kanan bawah."""
    queue, upward = iter(bits), True
    for right in (*range(SIZE - 1, 6, -2), 5, 3, 1):
        for row in reversed(range(SIZE)) if upward else range(SIZE):
            for col in (right, right - 1):
                if not used[row, col]:
                    grid[row, col] = next(queue, 0)
        upward = not upward


def _write_format(grid: np.ndarray, mask: int) -> None:
    value = rest = (LEVEL_Q << 3 | mask)
    for _ in range(10):
        rest = rest << 1 ^ (0x537 if rest >> 9 & 1 else 0)
    bits = _bits((value << 10 | rest) ^ 0x5412, 15)
    around = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8),
              (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    split = [(SIZE - 1 - i, 8) for i in range(7)] + [(8, SIZE - 8 + i) for i in range(8)]
    for bit, first, second in zip(bits, around, split):
        grid[first] = grid[second] = bit
    grid[SIZE - 8, 8] = 1


def _penalty(grid: np.ndarray) -> float:
    """Makin kecil makin mudah dipindai: menghindari deret panjang, blok, dan pola mirip mata."""
    score = 0.0
    for lines in (grid, grid.T):
        for line in lines:
            text = "".join(map(str, line))
            runs = text.replace("01", "0 1").replace("10", "1 0").split()
            score += sum(len(run) - 2 for run in runs if len(run) >= 5)
            score += 40 * sum(text.startswith(("10111010000", "00001011101"), i) for i in range(SIZE - 10))
    blocks = grid[1:, 1:] + grid[1:, :-1] + grid[:-1, 1:] + grid[:-1, :-1]
    score += 3 * np.count_nonzero((blocks == 0) | (blocks == 4))
    return score + 10 * (abs(grid.mean() * 100 - 50) // 5)


def matrix(text: str) -> np.ndarray:
    base, used = _fixed()
    _place(base, used, _payload(text))
    rows, cols = np.indices(base.shape)
    options = []
    for number, rule in enumerate(MASKS):
        grid = np.where(used, base, base ^ (rule(rows, cols) == 0))
        _write_format(grid, number)
        options.append(grid)
    return min(options, key=_penalty)


def svg(text: str) -> str:
    grid, side = matrix(text), SIZE + 2 * QUIET
    path = "".join(f"M{col + QUIET} {row + QUIET}h1v1h-1z" for row, col in np.argwhere(grid))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}" shape-rendering="crispEdges">'
            f'<path fill="#fff" d="M0 0h{side}v{side}H0z"/><path d="{path}"/></svg>')
