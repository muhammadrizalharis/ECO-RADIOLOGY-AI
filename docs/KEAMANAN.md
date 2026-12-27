# Keamanan

> **Bukan untuk pelayanan medis.** Aplikasi ini belum diaudit pihak luar dan tidak boleh diisi data pasien sungguhan.

Cara melaporkan celah ada di [`SECURITY.md`](../SECURITY.md). Halaman ini menjelaskan apa yang sudah dilindungi,
bagaimana caranya, dan apa yang belum.

## Yang dilindungi

Letak ditulis relatif terhadap `app/`.

| Ancaman | Perlindungan | Letak |
|---|---|---|
| Melihat pemeriksaan RS lain dengan menebak nomor | Tiap pencarian disaring menurut RS. "Milik RS lain" dan "tidak ada" dijawab sama. | `services/exams.py` |
| Melihat rujukan setelah persetujuan dicabut | Persetujuan diperiksa setiap kali, bukan hanya saat memindai. | `api/referrals.py` |
| Menebak kode kartu | 100 bit acak, 10 percobaan per orang dan 40 per RS dalam 15 menit, dan jawaban penolakannya sama. | `services/consents.py` |
| Kebocoran basis data | Kata sandi disimpan sebagai scrypt bergaram. Token sesi dan kode kartu hanya sidik SHA-256-nya. | `core/security.py` |
| Menebak kata sandi | 5 kali per akun dan 50 kali per alamat dalam 15 menit. Percobaan dihitung sebelum diperiksa, jadi mengirim serentak tidak menolong. | `api/auth.py` |
| Mencari nama akun yang ada | Jawabannya sama untuk akun yang ada dan yang tidak, dan hash tetap dihitung supaya lamanya mirip. | `core/security.py` |
| Mengangkat diri menjadi admin | Tidak ada pendaftaran. Peran hanya bisa diubah admin, dan tercatat. | `api/manage.py` |
| Admin yang ingin tahu | Admin tidak bisa membuka pemeriksaan, dan audit tidak memuat nama pasien. | `api/deps.py` |
| Formulir palsu dari situs lain (CSRF) | Semua perubahan butuh header `X-Requested-With`, yang tidak bisa dipasang situs lain. Halaman HTML tidak menerima perubahan sama sekali. Cookie-nya `SameSite=Strict`. | `core/middleware.py` |
| Skrip yang disisipkan (XSS) | Autoescape Jinja2 selalu aktif, skrip hanya mengisi teks, CSP hanya mengizinkan berkas milik aplikasi, dan cookie tidak terbaca skrip. | `web/render.py` |
| Domain palsu ke komputer lokal (DNS rebinding) | Hanya nama di `ALLOWED_HOSTS` yang dilayani. | `core/middleware.py` |
| Rumus berbahaya di Excel | Sel CSV yang diawali tanda rumus dinetralkan. | `services/audit.py` |
| Menghabiskan server | Batas ukuran permintaan, jumlah hash serentak, memori, prosesor, dan jumlah proses. | `core/`, `compose.yaml` |

Aplikasi tidak menerima unggahan, tidak memanggil program lain, dan tidak mengambil alamat dari pengguna. Container
berjalan sebagai pengguna biasa, tanpa hak istimewa, dan berkas aplikasinya hanya bisa dibaca.

`tests/test_access.py` mendaftar semua jalur beserta peran yang boleh memakainya. Jalur baru yang belum didaftarkan
membuat pengujian gagal.

## Yang belum dilindungi

- **Tidak ada verifikasi dua langkah.** Kata sandi yang bocor cukup untuk masuk.
- **Admin bisa membuat akun petugas di RS mana pun,** lalu masuk dengan akun itu. Perbuatannya tercatat di audit, tetapi
  tidak dicegah.
- **Nomor pemeriksaan berurutan untuk semua RS.** Dari nomor barunya, sebuah RS bisa memperkirakan jumlah pemeriksaan
  di RS lain.
- **Keterangan dan bacaan adalah teks bebas.** Aplikasi hanya mengingatkan, dan tidak bisa mencegah orang mengetik data
  sungguhan.
- **Orang lain bisa mengunci akun Anda selama 15 menit** dengan sengaja salah sandi lima kali. Sesi yang sudah terbuka
  tidak terpengaruh.
- **Hitungan percobaan disimpan di memori,** jadi kembali nol saat aplikasi dinyalakan ulang.
- **Basis data dan cadangannya tidak dienkripsi.** Siapa pun yang bisa membaca berkasnya bisa membaca isinya, kecuali
  kata sandi, token, dan kode kartu.
- **Catatan akses dan audit bisa diubah** oleh orang yang punya akses langsung ke berkas basis data.

Kelemahan rancangan persetujuannya dibahas di [PERSETUJUAN.md](PERSETUJUAN.md).

## Bila ingin dibuka ke jaringan

Bawaannya hanya bisa dibuka dari komputer yang menjalankannya. Sebelum mengubah itu:

1. Pasang proksi HTTPS di depan aplikasi, misalnya Caddy atau Nginx. Jangan membuka port aplikasi langsung ke
   jaringan. Kamera di halaman pindai juga hanya menyala lewat HTTPS atau `localhost`.
2. Isi `COOKIE_SECURE=true` dan `ALLOWED_HOSTS` dengan domain Anda.
3. Isi `FORWARDED_ALLOW_IPS` dengan alamat proksi seperti yang terlihat oleh aplikasi. Tanpa ini, semua orang terhitung
   dari satu alamat. Jangan diisi `*`, karena alamat pengirim jadi bisa dipalsukan.
4. Jadwalkan `scripts/cadangkan.sh`, lalu coba pulihkan sekali.
