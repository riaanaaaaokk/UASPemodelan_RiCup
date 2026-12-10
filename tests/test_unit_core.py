"""Unit test untuk lapisan yang tidak butuh HTTP: i18n, format tanggal, id, dan model."""
import os
import unittest
from datetime import datetime, timedelta, timezone

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from bson import ObjectId

from app import format_tanggal_panjang
from i18n import (
    DEFAULT_LANG,
    LITERAL_TRANSLATIONS,
    STATUS_TRANSLATIONS,
    SUPPORTED_LANGS,
    TEXTS,
    display_label,
    translate,
)
from routes.master import oid

from tests.support import Collection, Cursor, FakeDB
from timeutil import as_utc, now, to_local, today


class TranslateTests(unittest.TestCase):
    def test_known_key_is_translated_per_language(self):
        self.assertEqual(translate("payment_grouped_title", "id"), "Verifikasi pembayaran")
        self.assertEqual(translate("payment_grouped_title", "en"), "Payment verification")

    def test_placeholders_are_formatted(self):
        self.assertEqual(translate("payment_waiting", "id", count=2), "2 menunggu")
        self.assertEqual(translate("payment_status_queue", "id", count=2), "2 perlu verifikasi")
        self.assertEqual(translate("payment_status_queue", "en", count=2), "2 to review")

    def test_unknown_key_falls_back_to_the_key_itself_and_still_formats(self):
        self.assertEqual(translate("Kunci belum ada", "id"), "Kunci belum ada")
        self.assertEqual(translate("Kunci belum ada", "en"), "Kunci belum ada")
        self.assertEqual(translate("{count} belum ada", "id", count=3), "3 belum ada")

    def test_unknown_language_uses_default_catalog(self):
        self.assertEqual(translate("payment_grouped_title", "fr"), "Verifikasi pembayaran")

    def test_literal_and_status_fallbacks_apply_for_english(self):
        self.assertEqual(translate("diterima", "en"), STATUS_TRANSLATIONS["diterima"])
        literal_key = next(key for key in LITERAL_TRANSLATIONS if key not in TEXTS["en"])
        self.assertEqual(translate(literal_key, "en"), LITERAL_TRANSLATIONS[literal_key])

    def test_catalogs_stay_in_sync(self):
        self.assertEqual(SUPPORTED_LANGS, ("id", "en"))
        self.assertEqual(DEFAULT_LANG, "id")
        self.assertEqual(set(TEXTS["id"]), set(TEXTS["en"]))
        for key, value in TEXTS["id"].items():
            self.assertTrue(str(value).strip(), f"Nilai kosong untuk {key!r} (id)")
            self.assertTrue(str(TEXTS["en"][key]).strip(), f"Nilai kosong untuk {key!r} (en)")

    def test_payment_and_attendance_labels_cover_both_languages(self):
        for key in ("payment_filter_queue", "payment_filter_done", "payment_status_queue",
                    "payment_status_verified", "payment_status_empty", "payment_review",
                    "payment_approve", "attendance_filter_queue", "attendance_filter_done",
                    "attendance_status_done", "attendance_status_empty"):
            self.assertIn(key, TEXTS["id"])
            self.assertNotEqual(TEXTS["id"][key], TEXTS["en"][key], f"{key} belum diterjemahkan")


class DisplayLabelTests(unittest.TestCase):
    def test_english_translates_controlled_values(self):
        self.assertEqual(display_label("seminar", "en"), "Seminar")
        self.assertEqual(display_label("konferensi", "en"), "Conference")
        self.assertEqual(display_label("menunggu", "en"), "Pending")

    def test_indonesian_keeps_the_stored_value(self):
        self.assertEqual(display_label("seminar", "id"), "seminar")
        self.assertEqual(display_label("belum lengkap", "id"), "belum lengkap")

    def test_unknown_value_is_returned_as_is(self):
        self.assertEqual(display_label("nilai-baru", "en"), "nilai-baru")


class FormatTanggalTests(unittest.TestCase):
    def test_long_date_in_both_languages(self):
        self.assertEqual(format_tanggal_panjang("2026-12-22", "id"), "22 Desember 2026")
        self.assertEqual(format_tanggal_panjang("2026-12-22", "en"), "22 December 2026")

    def test_datetime_is_truncated_to_the_date(self):
        self.assertEqual(format_tanggal_panjang(datetime(2026, 1, 5, 9, 30), "id"), "5 Januari 2026")

    def test_empty_and_malformed_values_are_safe(self):
        self.assertEqual(format_tanggal_panjang(None), "-")
        self.assertEqual(format_tanggal_panjang(""), "-")
        self.assertEqual(format_tanggal_panjang("bukan-tanggal"), "bukan-tanggal")
        self.assertEqual(format_tanggal_panjang("2026-13-01"), "2026-13-01")


class TimeConventionTests(unittest.TestCase):
    """Satu konvensi: simpan UTC, tampilkan waktu lokal."""

    def test_now_is_aware_utc(self):
        value = now()
        self.assertEqual(value.tzinfo, timezone.utc)
        self.assertLess(abs((datetime.now(timezone.utc) - value).total_seconds()), 5)

    def test_naive_stored_values_are_read_as_utc(self):
        naive = datetime(2026, 12, 8, 12, 0)
        self.assertEqual(as_utc(naive), naive.replace(tzinfo=timezone.utc))

    def test_to_local_converts_with_the_given_timezone(self):
        utc = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        wib = timezone(timedelta(hours=7))
        self.assertEqual(to_local(utc, wib), datetime(2026, 12, 8, 19, 0))
        self.assertEqual(to_local(datetime(2026, 12, 8, 12, 0), wib), datetime(2026, 12, 8, 19, 0))

    def test_to_local_keeps_non_datetime_values(self):
        self.assertIsNone(to_local(None))
        self.assertEqual(to_local("2026-12-08"), "2026-12-08")

    def test_today_uses_local_date(self):
        self.assertEqual(today(), datetime.now().strftime("%Y-%m-%d"))

    def test_template_filter_shows_local_time(self):
        from app import app

        utc = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        with app.app_context():
            rendered = app.jinja_env.filters["waktu"](utc, "%Y-%m-%d %H:%M")
        self.assertEqual(rendered, to_local(utc).strftime("%Y-%m-%d %H:%M"))

    def test_template_filter_is_safe_for_empty_values(self):
        from app import app

        with app.app_context():
            self.assertEqual(app.jinja_env.filters["waktu"](None), "-")
            self.assertEqual(app.jinja_env.filters["waktu"](""), "-")


class IdentifierTests(unittest.TestCase):
    def test_oid_accepts_strings_and_object_ids(self):
        value = ObjectId()
        self.assertEqual(oid(value), value)
        self.assertEqual(oid(str(value)), value)

    def test_oid_rejects_invalid_values(self):
        with self.assertRaises(Exception):
            oid("bukan-object-id")


class FakeCollectionTests(unittest.TestCase):
    """Kontrak basis data tiruan yang dipakai tes integrasi."""

    def setUp(self):
        self.db = FakeDB({"items": [
            {"_id": ObjectId(), "nama": "b", "nilai": 2, "tags": ["x"]},
            {"_id": ObjectId(), "nama": "a", "nilai": 1, "tags": ["y"]},
            {"_id": ObjectId(), "nama": "c", "nilai": 3, "tags": ["x", "y"]},
        ]})

    def test_sort_skip_limit(self):
        names = [row["nama"] for row in self.db("items").find().sort("nilai", -1).skip(1).limit(1)]
        self.assertEqual(names, ["b"])

    def test_query_operators(self):
        items = self.db("items")
        self.assertEqual(len(items.find({"nilai": {"$gte": 2}})), 2)
        self.assertEqual(len(items.find({"nama": {"$regex": "^a", "$options": "i"}})), 1)
        self.assertEqual(len(items.find({"$or": [{"nama": "a"}, {"nama": "c"}]})), 2)
        self.assertEqual(len(items.find({"nama": {"$ne": "a"}})), 2)

    def test_projection_include_and_exclude(self):
        row = self.db("items").find_one({"nama": "a"}, {"nama": 1})
        self.assertEqual(set(row), {"_id", "nama"})
        row = self.db("items").find_one({"nama": "a"}, {"tags": 0})
        self.assertNotIn("tags", row)

    def test_find_returns_copies_so_routes_cannot_mutate_storage(self):
        row = self.db("items").find_one({"nama": "a"})
        row["nama"] = "diubah"
        self.assertEqual(self.db("items").find_one({"_id": row["_id"]})["nama"], "a")

    def test_update_set_inc_and_upsert(self):
        items = self.db("items")
        items.update_one({"nama": "a"}, {"$set": {"nilai": 9}})
        self.assertEqual(items.find_one({"nama": "a"})["nilai"], 9)
        items.update_one({"nama": "a"}, {"$inc": {"nilai": 1}})
        self.assertEqual(items.find_one({"nama": "a"})["nilai"], 10)
        items.update_one({"nama": "baru"}, {"$set": {"nilai": 1}}, upsert=True)
        self.assertIsNotNone(items.find_one({"nama": "baru"}))

    def test_update_many_updates_every_match(self):
        result = self.db("items").update_many({"nilai": {"$gte": 2}}, {"$set": {"ditinjau": True}})
        self.assertEqual(result.matched_count, 2)
        self.assertTrue(self.db("items").find_one({"nama": "b"})["ditinjau"])
        self.assertNotIn("ditinjau", self.db("items").find_one({"nama": "a"}))

    def test_distinct_and_delete(self):
        items = self.db("items")
        self.assertEqual(sorted(items.distinct("nama")), ["a", "b", "c"])
        items.delete_many({"tags": "x"})
        self.assertEqual(items.count_documents({}), 1)

    def test_cursor_with_none_values_sorts_last(self):
        cursor = Cursor([{"v": 2}, {"v": None}, {"v": 1}])
        self.assertEqual([row["v"] for row in cursor.sort("v", 1)], [1, 2, None])
        self.assertIsInstance(cursor, list)

    def test_collection_accepts_existing_collection_instance(self):
        collection = Collection()
        db = FakeDB({"x": collection})
        self.assertIs(db("x"), collection)


if __name__ == "__main__":
    unittest.main()
