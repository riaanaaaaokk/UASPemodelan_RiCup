"""Migrasi satu kali: stempel waktu lama (waktu lokal) → UTC.

Sebelum `timeutil.py` ada, kode menulis `datetime.now()` (waktu lokal server)
untuk pendaftaran, pembayaran, notifikasi, sertifikat, makalah, materi, dan
ulasan. Skrip ini menggeser nilai tersebut ke UTC agar sesuai konvensi baru
("simpan UTC, tampilkan waktu lokal").

- `attendance.checked_in_at` **tidak** disentuh: sejak awal sudah UTC.
- Nilai di-backup ke `backups/times_before_utc_<stempel>.json` sebelum diubah.
- Aman dijalankan ulang: penanda disimpan di koleksi `meta`.

Contoh:
    .\\.venv\\Scripts\\python.exe scripts\\migrate_time_utc.py            # lihat ringkasan
    .\\.venv\\Scripts\\python.exe scripts\\migrate_time_utc.py --apply    # tulis perubahan
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bson.json_util import dumps

from db import DB_NAME, col

MARKER_ID = "timezone_migration_utc"
FIELDS = {
    "events": ["created_at"],
    "registrations": ["tanggal_daftar"],
    "payments": ["tanggal_upload", "verified_at"],
    "notifications": ["tanggal"],
    "certificates": ["tanggal_terbit"],
    "pending_certificates": ["tanggal_upload"],
    "papers": ["tanggal_upload"],
    "materials": ["tanggal_upload"],
    "reviews": ["tanggal"],
}


def local_offset():
    """Selisih waktu lokal server terhadap UTC saat skrip dijalankan."""
    return datetime.now().astimezone().utcoffset()


def plan(offset):
    """Kumpulkan dokumen dan nilai baru tanpa menulis apa pun."""
    changes = []
    for name, fields in FIELDS.items():
        for document in col(name).find({}):
            for field in fields:
                value = document.get(field)
                if not isinstance(value, datetime) or value.tzinfo is not None:
                    continue
                changes.append((name, document["_id"], field, value, value - offset))
    return changes


def main():
    apply = "--apply" in sys.argv
    force = "--force" in sys.argv

    if col("meta").find_one({"_id": MARKER_ID}) and not force:
        print("Migrasi sudah pernah dijalankan (lihat koleksi meta). Pakai --force bila perlu.")
        return 0

    offset = local_offset()
    changes = plan(offset)
    print(f"Database    : {DB_NAME}")
    print(f"Offset lokal: {offset} (nilai lama digeser sebesar ini ke UTC)")
    print(f"Dokumen/nilai yang perlu diubah: {len(changes)}")
    for name, _, field, old, new in changes[:5]:
        print(f"  - {name}.{field}: {old} -> {new}")
    if len(changes) > 5:
        print(f"  … dan {len(changes) - 5} lainnya")

    if not changes:
        if apply:
            col("meta").update_one({"_id": MARKER_ID}, {"$set": {
                "applied_at": datetime.now(timezone.utc), "changes": 0}}, upsert=True)
        return 0

    if not apply:
        print("\nBelum ada yang diubah. Jalankan dengan --apply untuk menulis.")
        return 0

    backup_dir = Path(__file__).resolve().parent.parent / "backups"
    backup_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = backup_dir / f"times_before_utc_{stamp}.json"
    snapshot = {name: list(col(name).find({})) for name in FIELDS}
    backup_path.write_text(dumps(snapshot, indent=1), encoding="utf-8")
    print(f"Backup       : {backup_path}")

    touched = 0
    for name, document_id, field, old, new in changes:
        col(name).update_one({"_id": document_id}, {"$set": {field: new}})
        touched += 1

    col("meta").update_one({"_id": MARKER_ID}, {"$set": {
        "applied_at": datetime.now(timezone.utc),
        "offset": str(offset),
        "changes": touched,
        "backup": backup_path.name,
    }}, upsert=True)
    print(f"Selesai      : {touched} nilai diubah. Tampilan waktu lokal tidak berubah.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
