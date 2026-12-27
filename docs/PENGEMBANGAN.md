# Pengembangan

Butuh Python 3.12 atau lebih baru, dan Docker (hanya untuk uji alur). Node.js tidak wajib. Bila ada, dipakai untuk
memeriksa penulisan skrip.

```bash
./scripts/kembangkan.sh   # http://localhost:8000, dimuat ulang saat kode berubah
./scripts/periksa.sh      # pemeriksaan sebelum mengirim perubahan
./scripts/uji-alur.sh     # alur lengkap lewat peramban, di container sementara
```

Bila `python3` di komputer Anda lebih lama dari 3.12, sebutkan yang lain:
`PYTHON=python3.12 ./scripts/kembangkan.sh`.

Untuk mengisi data contoh saat mengembangkan:

```bash
PYTHONPATH=. .venv/bin/python contoh/isi_demo.py
```

Uji alur butuh Playwright:

```bash
pip install -r e2e/requirements.txt && playwright install chromium
```

Bila `opencv-python-headless` juga terpasang, kode QR di layar ikut dibaca balik. Bila tidak, tes itu dilewati.

## Yang diperiksa pengujian

| Berkas | Isi |
|---|---|
| `tests/test_access.py` | Semua jalur, peran yang boleh memakainya, dan pemisahan data antar RS |
| `tests/test_consents.py` | Kode, masa berlaku, pencabutan, dan pencatatan akses |
| `tests/test_auth.py`, `test_middleware.py` | Masuk, sesi, CSRF, host, ukuran permintaan, dan header |
| `tests/test_exams.py`, `test_manage.py` | Pemeriksaan, bacaan, rumah sakit, akun, dan audit |
| `tests/test_pages.py` | Teks jahat, label isian, dan aturan CSP di semua halaman |
| `tests/test_imaging.py`, `test_qr.py` | Phantom, penanda, komponen terhubung, dan QR |
| `tests/test_evaluasi.py` | Cara menilai penanda, dan tabel di `docs/PENANDA.md` masih sesuai |
| `tests/test_cli.py`, `test_klien.py` | Perintah pengelola, cadangan, data contoh, dan contoh klien |
| `e2e/` | Alur lengkap, serta penampil dengan papan ketik, tetikus, dan sentuhan |

## Kebiasaan di kode ini

- Data RS lain hanya boleh dibuka lewat `open_referral()`. Jangan membuat jalan kedua.
- Jalur baru wajib ditambahkan ke daftar di `tests/test_access.py`.
- Jangan memakai `|safe` di templat atau `innerHTML` di skrip. Ada tes yang menolaknya.
- Setelah mengubah API, jalankan `python scripts/tulis_api.py`.
- Setelah mengubah phantom atau penanda, salin hasil `python -m evaluasi` ke `docs/PENANDA.md`.

## Mengubah tabel

Edisi ini belum memakai migrasi. Tabel baru dibuat otomatis, tetapi perubahan pada tabel yang sudah ada tidak. Saat
mengembangkan, hapus `eco-radiology.db` agar dibuat ulang.

## Mencadangkan dan memulihkan

```bash
./scripts/cadangkan.sh                       # ke folder cadangan/
./scripts/pulihkan.sh cadangan/eco-....db    # data sekarang dicadangkan dulu
```

Setelah dipulihkan, semua orang harus masuk lagi. Kartu yang dicabut **setelah** cadangan dibuat akan berlaku kembali,
jadi periksa ulang kartu-kartunya. Jangan meng-commit folder `cadangan/`.
