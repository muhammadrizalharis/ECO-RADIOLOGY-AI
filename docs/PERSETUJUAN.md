# Persetujuan dan kode kartu

> **Bukan untuk pelayanan medis.** Halaman ini menjelaskan rancangan untuk belajar. Pasien, rumah sakit, dan
> citranya karangan, dan rancangannya belum pernah dinilai ahli hukum atau etik kesehatan.

Satu pertanyaan yang dijawab bagian ini: *kapan rumah sakit lain boleh melihat sebuah pemeriksaan?* Jawabannya:
hanya selama ada persetujuan pasien yang masih berlaku, dan hanya lewat satu pintu.

## Alurnya

```mermaid
sequenceDiagram
    participant A as Petugas RS asal
    participant S as Aplikasi
    participant P as Pasien
    participant B as RS rujukan
    A->>S: Buat kartu (masa berlaku, RS tujuan)
    S-->>A: Kode dan QR, sekali saja
    Note over S: Yang disimpan hanya sidik SHA-256
    A->>P: Kartu dicetak
    P->>B: Menyerahkan kartu
    B->>S: Kirim kode
    S-->>B: Rujukan dibuka, aksesnya dicatat
    B->>S: Lihat citra atau bacaan
    Note over S: Persetujuan diperiksa lagi setiap kali
    P->>A: Minta dicabut
    A->>S: Cabut
    S-->>B: Sudah berakhir (410)
```

## Tiga catatan yang terpisah

| Tabel | Isinya | Mengapa dipisah |
|---|---|---|
| `consents` | Persetujuan untuk satu pemeriksaan: sidik kode, masa berlaku, RS tujuan, waktu dicabut | Satu pemeriksaan bisa punya beberapa kartu, dan tiap kartu dicabut sendiri-sendiri |
| `referrals` | RS mana yang sudah memakai kartu mana | RS rujukan tidak perlu memindai kartu setiap kali, dan kodenya tidak perlu disimpan di sana |
| `access_log` | Siapa membuka apa, kapan, dari RS mana | Tetap ada walau persetujuannya sudah berakhir |

Rujukan **bukan** izin. Setiap kali dibuka, `open_referral()` di `app/api/referrals.py` memeriksa persetujuannya
lagi lalu mencatat aksesnya. Karena itu pencabutan langsung berlaku, juga untuk rujukan yang sudah pernah dibuka.

## Kapan sebuah kartu berlaku

Keempatnya harus benar:

1. Belum dicabut.
2. Belum lewat masa berlakunya, paling lama `MAX_CONSENT_DAYS` hari.
3. Rumah sakit asalnya masih aktif. Bila tidak, tidak ada lagi yang bisa mencabutnya.
4. RS yang memakai cocok, bila kartunya dibuat khusus untuk satu RS.

## Kodenya

Bentuknya `ECO-7K2M-Q9XA-04TB-WZ3F-H8NC`: awalan tetap, lalu 20 huruf acak.

| Keputusan | Alasan |
|---|---|
| 20 huruf dari 32 pilihan, 100 bit acak dari `secrets` | Tidak masuk akal ditebak, dengan atau tanpa pembatas |
| Tanpa huruf I, L, O, dan U | Tidak tertukar dengan angka saat diketik dari kartu. I dan L dibaca 1, O dibaca 0 |
| Yang disimpan hanya sidik SHA-256 | Orang yang membaca basis data tidak mendapat kode yang bisa dipakai. Hash lambat tidak perlu karena kodenya bukan pilihan manusia |
| Ditampilkan sekali | Akibat langsung dari keputusan di atas. Kartu hilang berarti buat kartu baru |
| QR berisi kodenya saja, bukan alamat web | Kode tidak ikut tersimpan di riwayat peramban, catatan server, atau proksi |
| Dikirim lewat isi `POST`, tidak pernah lewat alamat | Alasan yang sama |

QR dibuat sendiri di `app/imaging/qr.py`. Karena panjang kodenya tetap, cukup satu ukuran QR, dengan koreksi galat
tingkat Q supaya kartu yang lecek masih terbaca.

## Jawaban untuk kode yang ditolak

Kode salah ketik, sudah dicabut, kedaluwarsa, atau khusus untuk RS lain dijawab persis sama. Yang menebak tidak boleh
tahu apakah kodenya pernah ada. Akibatnya, petugas yang jujur pun tidak diberi tahu alasannya dan harus bertanya ke
RS asal.

Percobaan salah dibatasi 10 kali per orang dan 40 kali per rumah sakit dalam 15 menit. Setiap penolakan masuk ke
audit, tanpa menuliskan kode yang dicoba.

## Yang dilihat RS asal

Halaman pemeriksaan menampilkan tiap pembukaan: nama orang, rumah sakitnya, waktunya, kartu yang dipakai, dan apa
yang dibuka (halaman, citra, atau penanda). Pembukaan oleh orang di RS asal sendiri juga tercatat. Halaman itu
menampilkan 30 catatan terakhir; yang lebih lama tetap tersimpan di basis data.

## Yang belum dijawab rancangan ini

- **Kartu bisa dipakai siapa pun yang memegangnya,** selama ia punya akun di rumah sakit yang diizinkan. Aplikasi tidak
  bisa memastikan pasiennya benar-benar ada di sana. Pilih satu RS tujuan dan masa berlaku yang pendek untuk
  memperkecil risikonya.
- **Mencabut tidak menghapus yang sudah dilihat.** RS rujukan bisa saja sudah menyalin atau memotret citranya.
- **Pasien tidak punya akun.** Ia tidak bisa mencabut atau melihat catatan akses sendiri, dan harus lewat petugas RS asal.
- **Persetujuannya hanya satu kotak centang** yang diisi petugas. Tidak ada tanda tangan atau bukti dari pasien.
- **Tidak ada akses darurat** untuk pasien yang tidak sadar atau lupa membawa kartu.

Kelima hal itu harus dijawab lebih dulu dalam sistem yang sungguhan.

Pengujiannya ada di `tests/test_consents.py` dan `tests/test_access.py`.
