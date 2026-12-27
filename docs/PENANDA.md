# Penanda bantu

> **Bukan untuk pelayanan medis.** Penanda ini hanya bekerja pada phantom di aplikasi ini. Angka di bawah
> tidak berlaku untuk citra sungguhan.

Penanda bantu menaruh kotak pada gumpalan yang lebih terang atau lebih gelap daripada jaringan di sekitarnya.
Caranya ambang batas dan komponen terhubung, teknik pengolahan citra yang sudah lama ada. **Tidak ada
pembelajaran mesin,** tidak ada data latih, dan tidak ada angka keyakinan.

## Cara kerjanya

Kodenya ada di `app/imaging/marker.py`. Untuk tiap jenis lesi:

1. **Kaburkan** tiap irisan supaya deraunya berkurang.
2. **Ambil piksel** yang nilainya di dalam rentang tertentu, misalnya 46 sampai 90 HU untuk gumpalan terang
   di kepala.
3. **Kupas tepinya** dua piksel (hanya untuk lesi gelap). Batas dua organ punya nilai campuran yang tampak
   seperti lesi, dan kulit setipis itu habis terkupas.
4. **Kelompokkan** piksel yang bersentuhan, termasuk antar irisan (`app/imaging/components.py`).
5. **Saring** kelompok yang terlalu kecil, terlalu besar, menembus delapan irisan atau lebih, atau bentuknya
   tidak padat.
6. **Bandingkan** dengan cincin di sekelilingnya. Selisihnya harus cukup besar, dan sekelilingnya harus jaringan
   lunak. Dengan begitu isi usus yang dikelilingi lemak tidak ikut ditandai.

## Citra yang dipakai

Phantom dibuat oleh `app/imaging/phantom.py` dari elips dan derau. Letak, ukuran, dan kontras lesinya diketahui
karena aplikasi sendiri yang menaruhnya. Sekitar 30% phantom sengaja tidak punya lesi. Perkapuran kecil dan isi
usus yang terang ikut dibuat untuk mengecoh penanda.

Ambang dipilih dengan melihat phantom nomor 1 sampai 400. Tabel di bawah memakai nomor 5001 sampai 5300, yang tidak
ikut dipakai untuk memilih ambang.

## Hasilnya

Lesi dihitung ketemu bila ada tanda sejenis yang pusatnya di dalam lesi itu, dengan kelonggaran 2 piksel dan
1 irisan. Selang 95% dihitung dengan cara Wilson. Selang yang lebar berarti contohnya terlalu sedikit untuk
menyimpulkan banyak.

### Menurut ukuran

| Bagian | Lesi | Jari-jari | Ketemu | Sensitivitas | Selang 95% |
| --- | --- | --- | --- | --- | --- |
| kepala | terang | < 8 mm | 49 dari 57 | 86% | 75%–93% |
| kepala | terang | 8–15 mm | 60 dari 70 | 86% | 76%–92% |
| kepala | terang | ≥ 15 mm | 6 dari 6 | 100% | 61%–100% |
| kepala | gelap | < 8 mm | 4 dari 13 | 31% | 13%–58% |
| kepala | gelap | 8–15 mm | 41 dari 54 | 76% | 63%–85% |
| kepala | gelap | ≥ 15 mm | 13 dari 18 | 72% | 49%–88% |
| abdomen | terang | < 8 mm | 101 dari 120 | 84% | 77%–90% |
| abdomen | terang | 8–15 mm | 4 dari 4 | 100% | 51%–100% |
| abdomen | gelap | < 8 mm | 2 dari 8 | 25% | 7%–59% |
| abdomen | gelap | 8–15 mm | 30 dari 39 | 77% | 62%–87% |
| abdomen | gelap | ≥ 15 mm | 32 dari 42 | 76% | 61%–87% |

### Menurut kontras

| Bagian | Lesi | Kontras | Ketemu | Sensitivitas | Selang 95% |
| --- | --- | --- | --- | --- | --- |
| kepala | terang | 10–20 HU | 22 dari 39 | 56% | 41%–71% |
| kepala | terang | ≥ 20 HU | 93 dari 94 | 99% | 94%–100% |
| kepala | gelap | < 10 HU | 24 dari 50 | 48% | 35%–61% |
| kepala | gelap | 10–20 HU | 34 dari 35 | 97% | 85%–99% |
| abdomen | terang | ≥ 20 HU | 105 dari 124 | 85% | 77%–90% |
| abdomen | gelap | < 10 HU | 0 dari 7 | 0% | 0%–35% |
| abdomen | gelap | 10–20 HU | 12 dari 23 | 52% | 33%–71% |
| abdomen | gelap | ≥ 20 HU | 52 dari 59 | 88% | 77%–94% |

### Tanda yang keliru

Satu tanda yang membentang tiga irisan dihitung tiga kotak, karena sebanyak itulah yang terlihat orang.

| Bagian | Irisan | Kotak palsu | Kotak palsu per irisan | Phantom tanpa lesi yang bersih |
| --- | --- | --- | --- | --- |
| kepala | 4800 | 393 | 0.08 | 36 dari 82 |
| abdomen | 4800 | 220 | 0.05 | 69 dari 87 |

### Bila deraunya berubah

Derau bawaan aplikasi 8 HU. Tabel ini memakai 60 phantom pertama saja.

| Bagian | Derau | Terang ketemu | Gelap ketemu | Kotak palsu per irisan |
| --- | --- | --- | --- | --- |
| kepala | 4 HU | 23 dari 26 | 14 dari 21 | 0.06 |
| kepala | 8 HU | 23 dari 26 | 13 dari 21 | 0.06 |
| kepala | 12 HU | 25 dari 26 | 14 dari 21 | 0.20 |
| kepala | 16 HU | 25 dari 26 | 14 dari 21 | 1.78 |
| abdomen | 4 HU | 26 dari 29 | 8 dari 16 | 0.03 |
| abdomen | 8 HU | 26 dari 29 | 8 dari 16 | 0.03 |
| abdomen | 12 HU | 26 dari 29 | 9 dari 16 | 0.05 |
| abdomen | 16 HU | 26 dari 29 | 10 dari 16 | 0.06 |

## Cara membacanya

- **Kontras menentukan hampir segalanya.** Lesi gelap di kepala dengan kontras di bawah 10 HU terlewat sekitar separuhnya.
  Di perut, tidak satu pun yang ketemu.
- **Batu yang sangat kecil terlewat** karena pengaburan menurunkan nilainya sampai di bawah ambang.
- **Lebih dari separuh phantom kepala tanpa lesi tetap diberi tanda.** Penyebab utamanya perkapuran kecil dan ujung
  ventrikel. Dokter yang mengandalkan penanda akan sering memeriksa hal yang wajar.
- **Ambangnya rapuh.** Saat derau naik dari 8 menjadi 16 HU, kotak palsu di kepala menjadi sekitar 30 kali lipat.
- Phantom dan penandanya dibuat bersamaan untuk aplikasi ini, dan bentuk phantomnya sederhana. Karena itu hasilnya
  **cenderung terlalu bagus**.

Inilah alasan penanda dimatikan saat halaman dibuka, dan letak lesi yang sebenarnya baru bisa dilihat setelah
dokter menulis bacaannya.

## Mencoba sendiri

```bash
python -m evaluasi                        # tabel di atas
python -m evaluasi --mulai 1 --banyak 50  # rentang nomor lain
python -m evaluasi --mulai 1 --salah      # phantom mana yang meleset
```

Bila Anda mengubah ambang atau phantom, salin tabel yang baru ke halaman ini. Pengujian otomatis gagal selama
tabelnya tidak sama dengan hasil kode.
