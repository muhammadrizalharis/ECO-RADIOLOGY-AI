"""Pasien karangan. Namanya dibuat aplikasi, supaya tidak ada data orang sungguhan yang diketik."""
import secrets

_FIRST = ("Bunga", "Tono", "Sekar", "Joko", "Melati", "Rangga", "Wulan", "Bagas", "Intan", "Surya", "Laras", "Damar",
          "Kirana", "Galih", "Ratih", "Bayu")
_LAST = ("Karangan", "Rekaan", "Contoh", "Khayalan", "Fiktif", "Dongeng", "Misalnya")


def invent() -> tuple[str, int]:
    """(nama, umur)"""
    return f"{secrets.choice(_FIRST)} {secrets.choice(_LAST)}", 18 + secrets.randbelow(65)
