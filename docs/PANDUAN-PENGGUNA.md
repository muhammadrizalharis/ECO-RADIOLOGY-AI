# Panduan pengguna

> **Bukan untuk pelayanan medis.** Semua citra, nama, dan rumah sakit di aplikasi ini buatan. Jangan mengetik data
> orang sungguhan, dan jangan mengambil keputusan medis dari sini.

## Masuk

Akun dibuat oleh admin. Saat pertama masuk dengan kata sandi sementara, Anda diminta menggantinya dulu.

## Petugas

**Membuat pemeriksaan.** Buka **Pemeriksaan → Buat pemeriksaan**, pilih salah satu citra buatan, lalu simpan. Nama dan
umur pasien dibuat otomatis.

**Membuat kartu pasien.** Di halaman pemeriksaan, tekan **Buat kartu pasien**. Pilih masa berlaku dan rumah sakit
tujuannya, centang persetujuan, lalu cetak. Kodenya hanya muncul sekali.

**Mencabut persetujuan.** Tekan **Cabut** di bawah kartunya. Rumah sakit rujukan langsung kehilangan akses.

**Melihat siapa yang membuka.** Daftarnya ada di bagian bawah halaman pemeriksaan.

<img src="assets/kartu.png" width="100%" alt="Kartu pasien dengan kode QR, masa berlaku, dan peringatan bahwa kode hanya ditampilkan sekali">

## Dokter

Buka pemeriksaan yang **menunggu bacaan**, isi temuan dan kesan, lalu simpan. Bila perlu diperbaiki, tulis bacaan
baru. Yang lama tetap tersimpan.

## Menerima rujukan

1. Buka **Pindai kode**.
2. Ketik kode pada kartu, pakai pemindai USB, atau tekan **Pakai kamera** bila tombolnya ada.
3. Pemeriksaannya terbuka selama persetujuannya berlaku, dan bisa dibuka lagi dari menu **Rujukan**.

Tombol kamera hanya muncul di peramban yang bisa membaca QR sendiri (`BarcodeDetector`), misalnya Chrome di Android.

## Memakai penampil citra

Untuk papan ketik, pilih citranya dulu dengan `Tab`.

| Yang diinginkan | Tetikus atau sentuhan | Papan ketik |
|---|---|---|
| Ganti irisan | Roda tetikus, atau geser naik turun | `↑` `↓` |
| Level (terang gelap) | Pilih **Atur jendela**, geser naik turun | `←` `→` |
| Window (kontras) | Pilih **Atur jendela**, geser kiri kanan | `[` `]` |
| Perbesar | Penggeser **Perbesar**, atau dua jari | `+` `-` |
| Menggeser citra | Pilih **Geser**, lalu geser | Belum ada |
| Ukur jarak | Pilih **Ukur jarak**, tarik garis | `U`, panah, `Enter`, panah, `Enter` |
| Kembali ke awal | Tombol **Kembalikan** | `0` |

**Penanda bantu** menaruh kotak kuning pada gumpalan yang lebih terang atau lebih gelap. Kotaknya sering keliru dan
tidak semua lesi ditandai. Angkanya ada di [PENANDA.md](PENANDA.md). **Letak lesi sebenarnya** (garis putus-putus
hijau) baru bisa dibuka setelah ada bacaan dokter.

## Admin

| Menu | Yang bisa dilakukan |
|---|---|
| Rumah sakit | Menambah, mengganti nama, dan menonaktifkan. Menonaktifkan juga menghentikan kartu yang diterbitkannya. |
| Pengguna | Menambah akun, mengubah peran, menonaktifkan, dan menyetel ulang kata sandi |
| Audit | Melihat tindakan penting dan mengunduhnya sebagai CSV |

Kata sandi sementara hanya ditampilkan sekali. Sampaikan langsung kepada pemiliknya. Akun tidak bisa dipindah ke rumah
sakit lain. Buat akun baru, lalu nonaktifkan yang lama.
