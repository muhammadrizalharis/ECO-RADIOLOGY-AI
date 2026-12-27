"""Tulis docs/API.md dari kode, supaya dokumentasinya tidak pernah tertinggal.

    python scripts/tulis_api.py            menulis
    python scripts/tulis_api.py --periksa  gagal bila berkasnya sudah usang
"""
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AKAR))

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

BERKAS = AKAR / "docs" / "API.md"
PEMBUKA = """# API

> Berkas ini dibuat otomatis oleh `scripts/tulis_api.py`. Jangan disunting langsung.

- Semua jalur selain bertanda 🔓 butuh cookie sesi dari `POST /api/auth/login`.
- Permintaan selain `GET` wajib menyertakan header `X-Requested-With: eco` dan isi JSON.
- Kesalahan dikirim sebagai `{"detail": "pesan"}`. Isian yang salah disebut namanya di `fields`.
- Pemeriksaan milik rumah sakit lain dan nomor yang tidak ada sama-sama dijawab 404.
- Contoh pemakaian dari Python ada di `contoh/klien.py`.
"""
TERBUKA = {"/api/health", "/api/auth/login"}
NAMA_TIPE = {"string": "teks", "integer": "bilangan", "number": "angka", "boolean": "ya/tidak", "null": "kosong"}


def tipe(skema: dict, komponen: dict) -> str:
    if "$ref" in skema:
        return tipe(komponen[skema["$ref"].rsplit("/", 1)[-1]], komponen)
    if "anyOf" in skema:
        return " atau ".join(tipe(s, komponen) for s in skema["anyOf"])
    if "enum" in skema:
        return ", ".join(f"`{v}`" if v else "kosong" for v in skema["enum"])
    if "const" in skema:
        return f"harus `{str(skema['const']).lower()}`"
    batas = [f"{tanda}{int(skema[k])}" for k, tanda in (("minimum", "≥ "), ("maximum", "≤ "))
             if k in skema and skema[k] < 2**53]
    batas += [f"{kata} {skema[k]} huruf" for k, kata in (("minLength", "min."), ("maxLength", "maks.")) if k in skema]
    dasar = NAMA_TIPE[skema["type"]]
    return f"{dasar} ({', '.join(batas)})" if batas else dasar


def bagian(jalur: str, metode: str, op: dict, komponen: dict) -> str:
    gembok = " 🔓" if jalur in TERBUKA else ""
    baris = [f"### `{metode.upper()} {jalur}`{gembok}", ""]
    if "description" in op:
        baris += [op["description"], ""]
    isian = [(p["name"], p["schema"], p.get("required", False)) for p in op.get("parameters", [])]
    if "requestBody" in op:
        skema = komponen[op["requestBody"]["content"]["application/json"]["schema"]["$ref"].rsplit("/", 1)[-1]]
        isian += [(n, s, n in skema.get("required", [])) for n, s in skema["properties"].items()]
    if isian:
        baris += ["| Isian | Bentuk | Wajib |", "|---|---|---|"]
        baris += [f"| `{n}` | {tipe(s, komponen)} | {'ya' if wajib else 'tidak'} |" for n, s, wajib in isian] + [""]
    return "\n".join(baris)


def susun() -> str:
    skema = create_app(Settings(database_url="sqlite://")).openapi()
    komponen, kelompok = skema["components"]["schemas"], {}
    for jalur, isi in skema["paths"].items():
        for metode, op in isi.items():
            kelompok.setdefault(op["tags"][0], []).append(bagian(jalur, metode, op, komponen))
    return "\n".join([PEMBUKA, *(f"## {nama.capitalize()}\n\n" + "\n".join(b) for nama, b in kelompok.items())])


def main() -> int:
    isi = susun()
    if "--periksa" in sys.argv:
        if BERKAS.read_text(encoding="utf-8") != isi:
            print("docs/API.md sudah usang. Jalankan scripts/tulis_api.py.", file=sys.stderr)
            return 1
        return 0
    BERKAS.write_text(isi, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
