"""Satu konvensi waktu: **simpan UTC, tampilkan waktu lokal**.

MongoDB menyimpan datetime sebagai UTC tanpa zona. Sebelum modul ini ada,
sebagian kode memakai `datetime.now()` (waktu lokal server) sehingga nilai
tersimpan bercampur: jam lokal untuk pembayaran/pendaftaran/notifikasi, tetapi
UTC untuk check-in. Semua penulisan baru memakai `now()`, dan `to_local()`
dipakai saat menampilkan.
"""
from datetime import datetime, timezone


def now():
    """Waktu sekarang dalam UTC (aware) — nilai yang disimpan ke MongoDB."""
    return datetime.now(timezone.utc)


def today():
    """Tanggal lokal `YYYY-MM-DD` untuk aturan bisnis (kegiatan sudah lewat?)."""
    return datetime.now().strftime("%Y-%m-%d")


def as_utc(value):
    """Normalisasi nilai tersimpan menjadi datetime UTC aware.

    Nilai naive dari MongoDB dianggap UTC (begitulah BSON menyimpannya).
    """
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def to_local(value, tz=None):
    """UTC tersimpan → waktu lokal untuk ditampilkan (naive, siap di-format)."""
    utc = as_utc(value)
    if utc is None:
        return value
    return utc.astimezone(tz).replace(tzinfo=None)
