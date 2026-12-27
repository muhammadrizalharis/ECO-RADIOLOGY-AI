"""Penulis PNG skala abu-abu, cukup untuk gambar kecil di daftar pemeriksaan."""
import struct
import zlib

import numpy as np

from .phantom import Phantom


def _chunk(name: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


def encode(pixels: np.ndarray) -> bytes:
    height, width = pixels.shape
    rows = b"".join(b"\0" + row.tobytes() for row in pixels)
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(rows)) + _chunk(b"IEND", b""))


def preview(phantom: Phantom) -> bytes:
    """Irisan tengah dengan jendela bawaan."""
    center, width = phantom.anatomy.window
    middle = phantom.volume[len(phantom.volume) // 2].astype(np.float32)
    return encode(np.clip((middle - center + width / 2) / width * 255, 0, 255).astype(np.uint8))
