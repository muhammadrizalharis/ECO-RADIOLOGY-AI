<p align="center">
  <img src="docs/assets/hero.svg" width="100%" alt="ECO-RADIOLOGY, edisi terbuka: rujukan citra dengan persetujuan pasien">
</p>

<p align="center"><b>Pasien membawa kartu berkode QR, dan rumah sakit rujukan melihat citra serta bacaannya selama persetujuannya berlaku.</b></p>

<p align="center">
  <a href="../../actions/workflows/ci.yml"><img src="../../actions/workflows/ci.yml/badge.svg" alt="Uji otomatis"></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Jinja2-B41717?logo=jinja&logoColor=white" alt="Jinja2">
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white" alt="NumPy">
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Lisensi-MIT-0b5560" alt="Lisensi MIT">
</p>

<p align="center">
  <a href="#cara-kerja">Cara kerja</a> ·
  <a href="#tampilan">Tampilan</a> ·
  <a href="#fitur">Fitur</a> ·
  <a href="#penanda-bantu">Penanda bantu</a> ·
  <a href="#mulai-cepat">Mulai cepat</a> ·
  <a href="#dokumentasi">Dokumentasi</a>
</p>

> [!WARNING]
> **Untuk belajar, bukan untuk pelayanan medis.** Semua citra dibuat komputer, dan semua nama orang serta rumah sakit
> karangan. Aplikasi ini bukan alat kesehatan. Jangan mengisinya dengan data pasien sungguhan, dan jangan mengambil
> keputusan medis dari sini.

> **In English.** A small, working teaching edition of ECO-RADIOLOGY: inter-hospital imaging referral built around patient
> consent. All images are synthetic phantoms and all people are fictional. A patient carries a QR card, the receiving hospital
> scans it, and every access is recorded and can be revoked. Not for clinical use. The interface is in Indonesian.

## Tentang

Repositori ini adalah edisi terbuka dari **ECO-RADIOLOGY**, platform rujukan citra CT/MRI antar rumah sakit. Edisi ini
ditulis terpisah dari awal supaya inti gagasannya mudah dipelajari: *kapan rumah sakit lain boleh melihat citra seorang
pasien, dan bagaimana membuktikan siapa saja yang sudah melihatnya?*

| | Edisi terbuka ini | Versi asli |
|---|---|---|
| **Kode** | Terbuka, di repositori ini | Privat |
| **Citra** | Phantom buatan, tanpa unggahan | Citra CT/MRI yang diunggah rumah sakit |
| **Bantuan membaca** | Ambang batas klasik, hanya untuk phantom | Model pembelajaran mesin, tidak disertakan di sini |
| **Akun** | Dibuat admin, di komputer sendiri | Rumah sakit peserta |
| **Tujuan** | Belajar dan mencoba | Alat bantu skrining dan rujukan |

## Cara kerja

<p align="center">
  <img src="docs/assets/alur.svg" width="100%" alt="Alur: petugas memilih citra buatan, penanda bantu, dokter menulis bacaan, pasien membawa kartu QR, RS rujukan memindai">
</p>

1. **Petugas RS asal** membuat pemeriksaan dengan memilih citra buatan.
2. **Dokter** melihat citranya dan menulis bacaan. Penanda bantu boleh dinyalakan, boleh tidak.
3. **Pasien** (karangan) menyetujui, lalu mendapat kartu berkode QR yang masa berlakunya terbatas.
4. **RS rujukan** memindai atau mengetik kode itu, lalu melihat citra dan bacaannya.
5. **RS asal** melihat siapa saja yang membuka, dan bisa mencabut persetujuan kapan saja.

<p align="center">
  <img src="docs/assets/kartu-qr.svg" width="100%" alt="Animasi: kartu pasien dipindai, lalu RS rujukan melihat citra buatan dan aksesnya tercatat">
</p>

## Tampilan

<img src="docs/assets/penampil.png" width="100%" alt="Halaman pemeriksaan: penampil citra dengan garis ukur, penanda bantu, letak lesi sebenarnya, dan bacaan dokter">

<table>
<tr>
<td width="50%"><img src="docs/assets/kartu.png" alt="Kartu pasien dengan kode QR dan masa berlaku"></td>
<td width="50%"><img src="docs/assets/audit.png" alt="Halaman audit untuk admin"></td>
</tr>
</table>

<p align="center">
  <img src="docs/assets/hp.png" width="78%" alt="Tampilan di HP: dasbor, penampil citra, dan halaman pindai kode">
</p>

<sub>Semua citra, nama, dan rumah sakit pada gambar adalah karangan.</sub>

## Fitur

<table>
<tr>
<td valign="top" width="33%">

**🩻 Citra dan bacaan**

- Phantom mirip CT kepala dan perut, dengan letak lesi yang diketahui
- Penampil: ganti irisan, level dan window, perbesar, ukur jarak dalam mm
- Bisa dipakai dengan papan ketik, tetikus, dan sentuhan
- Bacaan dokter dengan riwayat perbaikan

</td>
<td valign="top" width="33%">

**🔁 Persetujuan dan rujukan**

- Kartu pasien siap cetak dengan kode QR
- Berlaku terbatas, bisa dicabut, bisa dikhususkan untuk satu rumah sakit
- Pindai lewat kamera (bila peramban mendukung), pemindai USB, atau ketik kode
- Setiap pembukaan terlihat oleh RS asal

</td>
<td valign="top" width="33%">

**🔒 Keamanan dan pengelolaan**

- Data RS lain tidak terlihat tanpa persetujuan, termasuk dengan menebak nomor
- Kode kartu hanya disimpan sidiknya, dan percobaan menebak dibatasi
- Peran petugas, dokter, dan admin. Admin tidak bisa membuka citra
- Audit, unduhan CSV, cadangan, dan pemulihan

</td>
</tr>
</table>

## Penanda bantu

Penanda menaruh kotak pada gumpalan yang lebih terang atau lebih gelap daripada sekitarnya, dengan ambang batas dan komponen
terhubung. **Ini bukan pembelajaran mesin, bukan diagnosis, dan hanya bekerja pada phantom di aplikasi ini.**

Mutunya diukur terhadap letak lesi yang diketahui, dan hasil yang jelek ikut ditulis. Misalnya, lesi samar sering terlewat,
dan lebih dari separuh phantom kepala tanpa lesi tetap diberi tanda. Tabel lengkapnya ada di
[docs/PENANDA.md](docs/PENANDA.md), dan pengujian otomatis menjaganya tetap sesuai dengan kode.

## Mulai cepat

Cukup dengan Docker:

```bash
git clone https://github.com/muhammadrizalharis/ECO-RADIOLOGY-AI.git
cd ECO-RADIOLOGY-AI
./scripts/mulai.sh admin
```

Skrip itu membangun aplikasi, menunggu sampai siap, lalu meminta kata sandi untuk admin pertama. Buka
**http://localhost:8000**.

<details>
<summary>Ingin langsung berisi data contoh?</summary>
<br>

Jalankan skripnya tanpa nama admin, lalu isi datanya. Tiga rumah sakit karangan dan akunnya langsung siap, dan kata sandinya
ditampilkan di akhir.

```bash
./scripts/mulai.sh
docker compose exec -T eco python - < contoh/isi_demo.py
```

</details>

<details>
<summary>Tanpa Docker (untuk mengembangkan)</summary>
<br>

Butuh Python 3.12 atau lebih baru.

```bash
./scripts/kembangkan.sh
```

</details>

## Arsitektur

```mermaid
flowchart LR
    U["👩‍⚕️ Petugas dan dokter"] --> W["🖥️ Halaman HTML<br/>Jinja2"]
    U -->|"fetch dengan header wajib"| API["⚡ API<br/>FastAPI"]
    W --> S["📋 Aturan persetujuan"]
    API --> S
    S --> DB[("💾 SQLite")]
    API --> I["🩻 Phantom, penanda, dan QR<br/>NumPy"]

    style S fill:#0b5560,stroke:#7ff0e6,color:#ffffff
    style U fill:#062c33,stroke:#1fc8c3,color:#d9f5f2
```

## Dokumentasi

| Dokumen | Isi |
|---|---|
| [Persetujuan](docs/PERSETUJUAN.md) | Alur persetujuan, kode kartu, dan yang belum terjawab |
| [Penanda bantu](docs/PENANDA.md) | Cara kerjanya dan seberapa sering ia salah |
| [Panduan pengguna](docs/PANDUAN-PENGGUNA.md) | Langkah untuk petugas, dokter, dan admin |
| [Arsitektur](docs/ARSITEKTUR.md) | Bagian-bagian aplikasi dan alasan rancangannya |
| [API](docs/API.md) | Semua jalur API |
| [Keamanan](docs/KEAMANAN.md) | Yang dilindungi dan yang belum |
| [Pengaturan](docs/PENGATURAN.md) | Semua variabel lingkungan |
| [Pengembangan](docs/PENGEMBANGAN.md) | Menjalankan, menguji, dan mengubah kode |

## Struktur

```text
app/
  api/        jalur JSON, satu-satunya tempat data diubah
  web/        halaman HTML
  services/   aturan persetujuan, pemeriksaan, akun, dan audit
  imaging/    phantom, penanda, komponen terhubung, dan QR
  core/       pengaturan, keamanan, dan basis data
  models/     tabel basis data
  templates/  templat Jinja2
  static/     gaya dan skrip peramban
evaluasi/     ukuran mutu penanda
contoh/       data contoh dan klien API
tests/        pengujian server
e2e/          uji alur lewat peramban
scripts/      memasang, memeriksa, dan mencadangkan
docs/         penjelasan rancangan dan API
```

## Pengujian

```bash
./scripts/periksa.sh    # semua pemeriksaan
./scripts/uji-alur.sh   # alur lengkap lewat peramban
```

## Kontribusi

Laporan masalah dan perbaikan dipersilakan. Baca [`CONTRIBUTING.md`](CONTRIBUTING.md) terlebih dahulu. Untuk celah keamanan,
ikuti [`SECURITY.md`](SECURITY.md). Jangan pernah mengirim citra atau data pasien sungguhan.

## Hak cipta dan lisensi

| | |
|---|---|
| 🔓 **Kode di repositori ini** | Lisensi [MIT](LICENSE), bebas dipakai dan diubah. |
| 🔒 **Versi asli ECO-RADIOLOGY** | © 2026 Muhammad Rizal Haris. Privat, bukan bagian dari repositori ini. |
| 🏥 **Nama, banner, dan logo** | ECO-RADIOLOGY tetap milik pemiliknya, tidak termasuk lisensi MIT. |

Versi aslinya dikembangkan sebagai bagian dari penelitian di Universitas Muhammadiyah Makassar.
