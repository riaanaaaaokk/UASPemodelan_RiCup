"""Menyiapkan koleksi, index, dan data awal di MongoDB (aman dijalankan ulang).

Tidak menghapus data. Koleksi, index, kategori, dan admin hanya dibuat jika belum ada.
Akun admin awal diambil dari env ADMIN_EMAIL dan ADMIN_PASSWORD.
"""
import os

from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError
from werkzeug.security import generate_password_hash

from db import DB_NAME, _client, database

CATEGORIES = [
    "Seminar Nasional",
    "Seminar Internasional",
    "Workshop",
    "Webinar",
    "Konferensi",
]

# Index per koleksi. Struktur dokumen dijelaskan di komentar.
COLLECTIONS = {
    # users: nama, email, password_hash, role ('admin'|'peserta'), nim_nip, no_telp, institusi
    "users": [([("email", ASCENDING)], {"unique": True})],
    # categories: nama
    "categories": [([("nama", ASCENDING)], {"unique": True})],
    # events: judul, tema, deskripsi, jenis ('seminar'|'workshop'|'webinar'|'konferensi'),
    #         kategori_id, tanggal (YYYY-MM-DD), waktu_mulai, waktu_selesai (HH:MM), lokasi, biaya, created_by, created_at
    "events": [([("tanggal", ASCENDING)], {})],
    # speakers: nama, foto, institusi, jabatan, profil
    "speakers": [],
    # event_speakers: event_id, speaker_id, peran ('narasumber'|'moderator')
    "event_speakers": [([("event_id", ASCENDING)], {})],
    # committees: event_id, user_id, nama, jabatan
    "committees": [([("event_id", ASCENDING)], {})],
    # sessions (rundown): event_id, judul, waktu_mulai, waktu_selesai, speaker_id, moderator_id
    "sessions": [([("event_id", ASCENDING)], {})],
    # registrations: user_id, event_id, status ('menunggu'|'diterima'|'ditolak'), tanggal_daftar
    "registrations": [
        ([("user_id", ASCENDING), ("event_id", ASCENDING)], {"unique": True}),
        ([("event_id", ASCENDING)], {}),
    ],
    # attendance: registration_id (unik), event_id, user_id, checked_in_at (UTC), checked_in_by
    "attendance": [
        ([("registration_id", ASCENDING)], {"unique": True}),
        ([("event_id", ASCENDING)], {}),
    ],
    # papers: registration_id, judul, file_path, tanggal_upload
    "papers": [([("registration_id", ASCENDING)], {})],
    # certificates: registration_id, nomor, kode_verifikasi, file_path, tanggal_terbit
    "certificates": [
        ([("registration_id", ASCENDING)], {"unique": True}),
        ([("nomor", ASCENDING)], {"unique": True}),
        ([("kode_verifikasi", ASCENDING)], {"unique": True}),
    ],
    # payments: registration_id, bukti_path, status, tanggal_upload, verified_by, verified_at
    "payments": [([("registration_id", ASCENDING)], {})],
    # notifications: user_id, judul, pesan, dibaca (bool), tanggal
    "notifications": [([("user_id", ASCENDING), ("dibaca", ASCENDING)], {})],
    # reviews: user_id, event_id, rating (1-5), komentar, tanggal
    "reviews": [([("user_id", ASCENDING), ("event_id", ASCENDING)], {"unique": True})],
}


def main():
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@kampus.ac.id")
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password:
        raise RuntimeError("ADMIN_PASSWORD belum diatur di environment.")

    for name, indexes in COLLECTIONS.items():
        coll = database[name]
        for keys, opts in indexes:
            coll.create_index(keys, **opts)

    for nama in CATEGORIES:
        database["categories"].update_one({"nama": nama}, {"$setOnInsert": {"nama": nama}}, upsert=True)

    if not database["users"].find_one({"email": admin_email}):
        try:
            database["users"].insert_one(
                {
                    "nama": "Administrator",
                    "email": admin_email,
                    "password_hash": generate_password_hash(admin_password),
                    "role": "admin",
                    "nim_nip": "",
                    "no_telp": "",
                    "institusi": "",
                }
            )
        except DuplicateKeyError:
            pass

    print(f"Database '{DB_NAME}' siap di {database.client.address}")
    print(f"Koleksi: {sorted(database.list_collection_names())}")
    print(f"Admin: {admin_email}")


if __name__ == "__main__":
    main()
