"""Isi basis data dengan tiga rumah sakit dan pemeriksaan contoh, semuanya karangan.

    PYTHONPATH=. python contoh/isi_demo.py

Hanya untuk mencoba. Kata sandi semua akun demo dibuat acak dan ditampilkan sekali di akhir.
"""
import random
import secrets
import sys
from datetime import timedelta

from app.core.config import load
from app.core.database import Base, make_engine, now
from app.models import Role, User
from app.services import consents, exams
from app.services.accounts import create_user, save_hospital
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

RUMAH_SAKIT = [
    ("RS Karangan Melati", "Kota Karangan", "melati", "Rina Rekaan", "dr. Tirta Khayalan"),
    ("RS Karangan Kenanga", "Kota Dongeng", "kenanga", "Yoga Contoh", "dr. Nadia Misalnya"),
    ("RS Karangan Anggrek", "Kota Misalnya", "anggrek", "Dewi Fiktif", "dr. Bima Rekaan"),
]
BACAAN = {
    "kepala": ("Tampak gumpalan yang lebih terang daripada jaringan di sekitarnya. Garis tengah tidak bergeser.",
               "Gumpalan terang pada citra buatan. Contoh bacaan untuk latihan."),
    "abdomen": ("Organ besar tampak simetris. Ada bercak kecil yang lebih terang di sisi kiri.",
                "Bercak terang pada citra buatan. Contoh bacaan untuk latihan."),
}


def main() -> int:
    engine = make_engine(load().database_url)
    Base.metadata.create_all(engine)
    acak, sandi = random.Random(7), secrets.token_urlsafe(12)
    with sessionmaker(engine).begin() as db:
        if db.scalar(select(User.id).limit(1)):
            print("Basis data sudah berisi akun, tidak ada yang diubah.", file=sys.stderr)
            return 1
        petugas, dokter = [], []
        for nama, kota, kode, nama_petugas, nama_dokter in RUMAH_SAKIT:
            rs = save_hospital(db, nama, kota)
            petugas.append(create_user(db, rs, f"petugas-{kode}", nama_petugas, sandi, Role.OFFICER))
            dokter.append(create_user(db, rs, f"dokter-{kode}", nama_dokter, sandi, Role.DOCTOR))
        create_user(db, petugas[0].hospital, "demo-admin", "Admin Rekaan", sandi, Role.ADMIN)

        for nomor in range(15):
            asal, bagian = nomor % 3, acak.choice(["kepala", "abdomen"])
            pemeriksaan = exams.create_exam(db, petugas[asal], bagian, acak.randint(1, 999), "Contoh untuk latihan")
            pemeriksaan.created_at = now() - timedelta(days=15 - nomor, minutes=acak.randint(0, 600))
            if nomor % 4 != 3:
                exams.add_reading(db, dokter[asal], pemeriksaan, *BACAAN[bagian])
            if nomor < 6:
                _, kode = consents.create_consent(db, petugas[asal], pemeriksaan, days=7)
                rujukan = consents.redeem(db, dokter[(asal + 1) % 3], kode)
                exams.log_access(db, dokter[(asal + 1) % 3], pemeriksaan, "memakai kode", rujukan.consent)
        nama_akun = ["demo-admin", *(akun.username for akun in petugas + dokter)]
    print("Siap:", ", ".join(nama_akun))
    print(f"Kata sandi semuanya: {sandi}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
