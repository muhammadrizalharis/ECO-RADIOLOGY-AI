# Arsitektur

Satu proses Python, satu berkas SQLite, dan HTML yang dirender server. Tidak ada langkah build dan tidak ada layanan
luar.

## Bagian-bagiannya

| Folder | Tugas | Aturannya |
|---|---|---|
| `app/web/` | Halaman HTML | Hanya membaca. Tidak ada halaman yang menerima perubahan |
| `app/api/` | Jalur JSON | Semua perubahan lewat sini, dengan header wajib |
| `app/services/` | Aturan aplikasi | Menerima pengguna dan menyaring menurut rumah sakitnya |
| `app/imaging/` | Phantom, penanda, QR, PNG | Tidak menyentuh basis data |
| `app/models/` | Tabel | Tidak berisi aturan selain status kartu |
| `app/static/` | CSS dan skrip | Skrip biasa tanpa pustaka |

## Perjalanan sebuah pemeriksaan

1. Petugas memilih phantom. Nama dan umur pasien dibuat `services/patients.py`.
2. Halaman pemeriksaan memuat `penampil.js`, yang mengunduh semua irisan sekali sebagai bilangan 16 bit.
3. Peramban mewarnai irisan menurut level dan window, jadi menggesernya tidak perlu bertanya ke server.
4. Penanda dihitung server hanya bila kotaknya dicentang.
5. Dokter menulis bacaan. Barulah letak lesi yang sebenarnya boleh dibuka.
6. Petugas membuat kartu. Lanjutannya ada di [PERSETUJUAN.md](PERSETUJUAN.md).

## Keputusan rancangan

| Keputusan | Alasan |
|---|---|
| Citra tidak disimpan | Bagian tubuh dan nomor phantom sudah menentukannya, dan membuatnya hanya butuh puluhan milidetik. Akibatnya, mengubah pembuat phantom ikut mengubah citra pemeriksaan lama. |
| Tidak ada unggahan | Menghindari data pasien sungguhan, sekaligus menghapus satu golongan celah. |
| Halaman dirender server, formulir dikirim `fetch` | Halaman tetap sederhana, dan perlindungan CSRF cukup satu aturan: tanpa header wajib, ditolak. Akibatnya, JavaScript harus menyala. |
| Nilai HU mentah dikirim ke peramban | Level, window, dan nilai di penunjuk bisa dihitung tanpa bolak-balik ke server. Ukurannya sekitar 1,2 MB per pemeriksaan. |
| Bacaan tidak pernah ditimpa | Perbaikan ditulis sebagai bacaan baru, dan yang lama tetap terlihat. |
| Admin tidak bisa membuka citra | Mengelola akun tidak butuh data pasien. |
| Setiap transaksi langsung mengambil kunci tulis | "Periksa lalu simpan" tidak bisa disela. Cukup untuk belajar, tetapi membatasi jumlah permintaan serentak. |
| Pembatas percobaan disimpan di memori | Sederhana. Hanya benar selama aplikasinya satu proses. |

## Menambah bagian tubuh

1. Buat berkas baru di `app/imaging/` dengan fungsi `draw()`, seperti `head.py`.
2. Daftarkan di `ANATOMIES` di `phantom.py`, lalu tambahkan namanya ke `Anatomy` di `schemas/exam.py`.
3. Tulis aturan penandanya di `RULES` di `marker.py`.
4. Beri batas ukuran lesinya di tabel evaluasi bila perlu, jalankan `python -m evaluasi`, lalu salin tabelnya ke
   [PENANDA.md](PENANDA.md).
