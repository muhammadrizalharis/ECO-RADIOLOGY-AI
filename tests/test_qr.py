import re

import numpy as np
import pytest

from app.imaging.qr import _multiply, check_bytes, matrix, svg

CODE = "ECO-0123-4567-89AB-CDEF-GHJK"
# Dibandingkan dengan pustaka segno 1.6.6 dan dibaca balik dengan OpenCV saat pembuatnya ditulis.
EXPECTED = """
1fc3c7f 105ee41 1749d5d 175295d 175ed5d 104c541 1fd557f 0012b00 0bd76da 18384c5 11665fc 1d850e7 08faeae
1124c80 1c5952d 15b9b6d 10c73fa 001a516 1fce75b 105c51c 17599fa 175dc39 174b957 1054b26 1fc08e3
""".split()


def test_matrix_matches_a_known_good_code():
    assert [f"{int(''.join(map(str, row)), 2):07x}" for row in matrix(CODE)] == EXPECTED


def test_check_bytes_make_the_message_divisible():
    """Pesan yang benar bernilai nol di semua akar polinom pembangkit."""
    message = list(range(22))
    message += check_bytes(message)
    root = 1
    for _ in range(22):
        value = 0
        for byte in message:
            value = _multiply(value, root) ^ byte
        assert value == 0
        root = _multiply(root, 2)


def test_svg_draws_every_dark_square_once():
    image = svg(CODE)
    squares = re.findall(r"M(\d+) (\d+)h1v1h-1z", image)
    assert len(squares) == len(set(squares)) == np.count_nonzero(matrix(CODE))
    assert all(4 <= int(x) < 29 and 4 <= int(y) < 29 for x, y in squares), "tepi kosong empat kotak harus ada"


def test_text_that_does_not_fit_is_refused():
    with pytest.raises(ValueError):
        matrix("A" * 30)
    with pytest.raises(ValueError):
        matrix("huruf kecil")
