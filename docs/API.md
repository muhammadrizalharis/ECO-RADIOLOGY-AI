# API

> Berkas ini dibuat otomatis oleh `scripts/tulis_api.py`. Jangan disunting langsung.

- Semua jalur selain bertanda 🔓 butuh cookie sesi dari `POST /api/auth/login`.
- Permintaan selain `GET` wajib menyertakan header `X-Requested-With: eco` dan isi JSON.
- Kesalahan dikirim sebagai `{"detail": "pesan"}`. Isian yang salah disebut namanya di `fields`.
- Pemeriksaan milik rumah sakit lain dan nomor yang tidak ada sama-sama dijawab 404.
- Contoh pemakaian dari Python ada di `contoh/klien.py`.

## Sistem

### `GET /api/health` 🔓

Dipakai Docker untuk tahu aplikasinya siap.

### `GET /api/phantoms/{anatomy}/{number}.png`

Irisan tengah sebuah phantom.

| Isian | Bentuk | Wajib |
|---|---|---|
| `anatomy` | `kepala`, `abdomen` | ya |
| `number` | bilangan (≥ 1, ≤ 9999) | ya |

## Akun

### `POST /api/auth/login` 🔓

Membuka sesi dan memasang cookie.

| Isian | Bentuk | Wajib |
|---|---|---|
| `username` | teks | ya |
| `password` | teks (maks. 128 huruf) | ya |

### `POST /api/auth/logout`

Menghapus sesi di server, bukan hanya cookienya.

### `GET /api/auth/me`

### `POST /api/auth/password`

Sesi lain milik akun ini ikut berakhir.

| Isian | Bentuk | Wajib |
|---|---|---|
| `old` | teks (maks. 128 huruf) | ya |
| `new` | teks (min. 10 huruf, maks. 128 huruf) | ya |

## Pemeriksaan

### `GET /api/exams`

Dua puluh per halaman, yang terbaru di depan.

| Isian | Bentuk | Wajib |
|---|---|---|
| `q` | teks (maks. 60 huruf) | tidak |
| `page` | bilangan (≥ 1, ≤ 10000) | tidak |
| `status` | kosong, `menunggu`, `selesai` | tidak |

### `POST /api/exams`

Khusus petugas. Nama dan umur pasien dibuat aplikasi, tidak bisa dikirim.

| Isian | Bentuk | Wajib |
|---|---|---|
| `anatomy` | `kepala`, `abdomen` | ya |
| `phantom` | bilangan (≥ 1, ≤ 9999) | ya |
| `note` | teks (maks. 200 huruf) | tidak |

### `GET /api/exams/{exam_id}`

| Isian | Bentuk | Wajib |
|---|---|---|
| `exam_id` | bilangan (≥ 1) | ya |

### `GET /api/exams/{exam_id}/volume`

Semua irisan sebagai int16 little-endian (irisan, baris, kolom) dalam satuan HU.

| Isian | Bentuk | Wajib |
|---|---|---|
| `exam_id` | bilangan (≥ 1) | ya |

### `GET /api/exams/{exam_id}/markers`

Hasil penanda bantu. Bukan diagnosis.

| Isian | Bentuk | Wajib |
|---|---|---|
| `exam_id` | bilangan (≥ 1) | ya |

### `POST /api/exams/{exam_id}/readings`

Khusus dokter. Bacaan lama tidak ditimpa.

| Isian | Bentuk | Wajib |
|---|---|---|
| `exam_id` | bilangan (≥ 1) | ya |
| `findings` | teks (min. 3 huruf, maks. 2000 huruf) | ya |
| `impression` | teks (min. 3 huruf, maks. 2000 huruf) | ya |

### `POST /api/exams/{exam_id}/consents`

Khusus petugas. Kode dan gambar QR hanya ada di jawaban ini.

| Isian | Bentuk | Wajib |
|---|---|---|
| `exam_id` | bilangan (≥ 1) | ya |
| `days` | bilangan (≥ 1, ≤ 365) | ya |
| `only_hospital_id` | bilangan (≥ 1) atau kosong | tidak |
| `agreed` | harus `true` | ya |

### `POST /api/consents/{consent_id}/revoke`

Khusus petugas RS asal. Berlaku seketika untuk semua RS rujukan.

| Isian | Bentuk | Wajib |
|---|---|---|
| `consent_id` | bilangan (≥ 1) | ya |

## Rujukan

### `GET /api/referrals`

Rujukan yang pernah dibuka RS ini, tanpa data pasien.

### `POST /api/referrals`

Menukar kode kartu dengan rujukan. Dibatasi 10 kali salah per orang dan 40 per RS dalam 15 menit.

| Isian | Bentuk | Wajib |
|---|---|---|
| `code` | teks (min. 1 huruf, maks. 80 huruf) | ya |

### `GET /api/referrals/{referral_id}`

Dijawab 410 bila persetujuannya sudah dicabut atau berakhir.

| Isian | Bentuk | Wajib |
|---|---|---|
| `referral_id` | bilangan (≥ 1) | ya |

### `GET /api/referrals/{referral_id}/volume`

Bentuknya sama dengan citra pemeriksaan sendiri.

| Isian | Bentuk | Wajib |
|---|---|---|
| `referral_id` | bilangan (≥ 1) | ya |

### `GET /api/referrals/{referral_id}/markers`

Hasil penanda bantu. Bukan diagnosis.

| Isian | Bentuk | Wajib |
|---|---|---|
| `referral_id` | bilangan (≥ 1) | ya |

## Admin

### `POST /api/manage/hospitals`

| Isian | Bentuk | Wajib |
|---|---|---|
| `name` | teks | ya |
| `city` | teks | ya |
| `active` | ya/tidak | tidak |

### `PUT /api/manage/hospitals/{hospital_id}`

Menonaktifkan RS mengakhiri sesi semua akunnya dan menghentikan kartu yang ia terbitkan.

| Isian | Bentuk | Wajib |
|---|---|---|
| `hospital_id` | bilangan (≥ 1) | ya |
| `name` | teks | ya |
| `city` | teks | ya |
| `active` | ya/tidak | tidak |

### `POST /api/manage/users`

Kata sandi sementaranya hanya ada di jawaban ini dan wajib diganti saat pertama masuk.

| Isian | Bentuk | Wajib |
|---|---|---|
| `username` | teks | ya |
| `name` | teks | ya |
| `role` | `petugas`, `dokter`, `admin` | ya |
| `hospital_id` | bilangan (≥ 1) | ya |

### `PUT /api/manage/users/{user_id}`

Menonaktifkan akun mengakhiri sesinya. Admin terakhir tidak bisa diturunkan.

| Isian | Bentuk | Wajib |
|---|---|---|
| `user_id` | bilangan (≥ 1) | ya |
| `role` | `petugas`, `dokter`, `admin` | ya |
| `active` | ya/tidak | ya |

### `POST /api/manage/users/{user_id}/password`

Membuat kata sandi sementara baru dan mengakhiri semua sesi akun itu.

| Isian | Bentuk | Wajib |
|---|---|---|
| `user_id` | bilangan (≥ 1) | ya |

### `GET /api/manage/audit.csv`

Paling banyak 5.000 baris terbaru.

| Isian | Bentuk | Wajib |
|---|---|---|
| `action` | teks (maks. 30 huruf) | tidak |
