# Pengaturan

Semuanya opsional dan dibaca dari variabel lingkungan saat aplikasi mulai. Nilai yang salah membuat aplikasi berhenti
dengan pesan yang menyebut nama pengaturannya.

```bash
MAX_CONSENT_DAYS=30 SESSION_HOURS=4 docker compose up --detach
```

## Aplikasi

| Nama | Bawaan | Boleh diisi | Arti |
|---|---|---|---|
| `SESSION_HOURS` | `8` | 1–72 | Lama sesi masuk berlaku |
| `MAX_CONSENT_DAYS` | `90` | 1–365 | Masa berlaku kartu yang paling lama |
| `TIMEZONE` | `Asia/Makassar` | Nama zona waktu | Zona waktu yang ditampilkan |
| `COOKIE_SECURE` | `false` | `true`, `false` | Cookie hanya dikirim lewat HTTPS |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Dipisah koma | Alamat yang boleh dipakai membuka aplikasi |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Alamat IP | Proksi yang dipercaya menyebut alamat pengunjung |
| `DATABASE_URL` | `sqlite:///eco-radiology.db` | SQLite | Letak basis data; di Docker sudah diatur ke volume `data` |

## Docker

| Nama | Bawaan | Arti |
|---|---|---|
| `PORT` | `8000` | Port di komputer Anda |

## Yang tidak bisa diatur

Batas percobaan kata sandi dan kode kartu ditulis di `app/main.py`, bukan sebagai pengaturan, supaya tidak dilonggarkan
tanpa sadar.
