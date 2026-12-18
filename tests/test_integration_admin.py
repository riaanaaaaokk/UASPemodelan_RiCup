"""Integration test: halaman admin & peserta lewat klien HTTP Flask.

Database diganti `tests.support.FakeDB`, jadi tidak ada koneksi MongoDB asli.
"""
import os
import re
import unittest

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from datetime import datetime

from app import format_tanggal_panjang
from tests.support import Harness, demo_data
from timeutil import to_local


def waktu_lokal(naive_utc):
    """Bentuk tampilan "8 Desember 2026, 12:00" untuk nilai UTC tersimpan."""
    local = to_local(naive_utc)
    return f"{format_tanggal_panjang(local.strftime('%Y-%m-%d'))}, {local.strftime('%H:%M')}"

ADMIN_PAGES = (
    "/admin/attendance",
    "/admin/categories",
    "/admin/events/new",
    "/admin/participants",
    "/admin/participants/new",
    "/admin/payments",
    "/admin/registrations",
    "/admin/speakers",
    "/admin/speakers/new",
)

PARTICIPANT_PAGES = ("/", "/events", "/notifications", "/my-registrations", "/my-history", "/sertifikat")


def cards(html):
    """Pecah halaman menjadi kartu akordeon: keadaan, terbuka, judul, dan lencana."""
    chunks = html.split('<details class="panel-card event-accordion"')[1:]
    parsed = []
    for chunk in chunks:
        head = chunk.split("</summary>", 1)[0]
        title = re.search(r'event-accordion__title">(.*?)</span>', head, re.S)
        pill = re.search(r'<span class="badge[^"]*">(.*?)</span>', head, re.S)
        state = re.search(r'data-board-state="(\w+)"', head)
        parsed.append({
            "open": bool(re.search(r"\bopen\b(?=>)", head)),
            "title": title.group(1).strip() if title else None,
            "state": state.group(1) if state else None,
            "pill": re.sub(r"<[^>]+>", "", pill.group(1)).strip() if pill else None,
        })
    return parsed


def tab_counts(html):
    return re.findall(r'data-board-filter="(\w+)"[\s\S]*?filter-board__count">(\d+)<', html)


def raw_i18n_keys(html):
    """Token seperti ``payment_review`` berarti kunci terjemahan bocor ke halaman."""
    return sorted({token for token in re.findall(r"\b(?:payment|attendance)_[a-z_]+\b", html)})


class PageTestCase(unittest.TestCase):
    collections = None

    def setUp(self):
        collections, self.ids = demo_data() if self.collections is None else self.collections()
        self.harness = Harness(collections)
        self.admin = self.harness.db("users").find_one({"_id": self.ids["admin"]}) \
            if hasattr(self, "ids") else None
        self.client = self.harness.client(self.admin)

    def tearDown(self):
        self.harness.stop()


class PaymentsPageTests(PageTestCase):
    def test_queue_events_come_first_and_are_open(self):
        response = self.client.get("/admin/payments")
        self.assertEqual(response.status_code, 200)
        rendered = cards(response.get_data(as_text=True))

        self.assertEqual([card["title"] for card in rendered],
                         ["Seminar Antrean", "Konferensi Selesai", "Webinar Tanpa Bukti"])
        self.assertEqual([card["state"] for card in rendered], ["queue", "done", "done"])
        self.assertTrue(rendered[0]["open"], "kegiatan berantrean harus terbuka default")
        self.assertFalse(rendered[1]["open"])
        self.assertFalse(rendered[2]["open"])

    def test_header_tabs_and_pills_state_the_queue_in_words(self):
        body = self.client.get("/admin/payments").get_data(as_text=True)
        self.assertEqual(tab_counts(body), [("all", "3"), ("queue", "1"), ("done", "2")])
        self.assertEqual([card["pill"] for card in cards(body)],
                         ["2 perlu verifikasi", "Terverifikasi", "Belum ada bukti"])

    def test_metadata_is_human_readable(self):
        body = self.client.get("/admin/payments").get_data(as_text=True)
        self.assertIn('<time datetime="2026-12-22">22 Desember 2026</time>', body)
        self.assertIn("Seminar", body)
        self.assertNotIn("2026-12-08 12:00", body)
        self.assertIn(waktu_lokal(datetime(2026, 12, 8, 12, 0)), body)

    def test_no_translation_keys_leak(self):
        body = self.client.get("/admin/payments").get_data(as_text=True)
        self.assertEqual(raw_i18n_keys(body), [])

    def test_english_view_translates_the_page(self):
        english = self.harness.client(self.admin, lang="en").get("/admin/payments").get_data(as_text=True)
        self.assertIn("Needs review", english)
        self.assertIn("2 to review", english)
        self.assertIn("Done", english)
        self.assertEqual(raw_i18n_keys(english), [])

    def test_filter_markup_supports_client_side_filtering(self):
        body = self.client.get("/admin/payments").get_data(as_text=True)
        self.assertIn('data-filter-board', body)
        self.assertIn("data-board-filter", body)
        self.assertIn('data-board-state="queue"', body)
        self.assertIn("data-empty=", body)

    def test_pagination_second_page_and_invalid_page(self):
        self.assertEqual(self.client.get("/admin/payments?page_x=1").status_code, 200)
        for page in ("0", "99"):
            response = self.client.get(f"/admin/payments?page_{self.ids['event_queue']}={page}")
            self.assertEqual(response.status_code, 200)
        response = self.client.get(f"/admin/payments?page_{self.ids['event_queue']}=abc")
        self.assertEqual(response.status_code, 400)


class PaymentsVerifyTests(PageTestCase):
    def test_accepting_a_payment_updates_status_and_returns_to_queue(self):
        response = self.client.post(
            f"/admin/payments/{self.ids['pay1']}/verify",
            data={"status": "diterima", "back": "/admin/payments"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/admin/payments"))

        payment = self.harness.record("payments", self.ids["pay1"])
        self.assertEqual(payment["status"], "diterima")
        self.assertEqual(payment["verified_by"], self.ids["admin"])
        self.assertIsNotNone(payment["verified_at"])

        follow = self.client.get("/admin/payments").get_data(as_text=True)
        self.assertIn("Status pembayaran diperbarui.", follow)
        self.assertEqual(cards(follow)[0]["pill"], "1 perlu verifikasi")

    def test_rejecting_a_payment_updates_status(self):
        self.client.post(f"/admin/payments/{self.ids['pay2']}/verify",
                         data={"status": "ditolak", "back": "/admin/payments"})
        self.assertEqual(self.harness.record("payments", self.ids["pay2"])["status"], "ditolak")

    def test_invalid_status_is_rejected_without_touching_data(self):
        response = self.client.post(f"/admin/payments/{self.ids['pay1']}/verify",
                                    data={"status": "entah"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.harness.record("payments", self.ids["pay1"])["status"], "menunggu")

    def test_unknown_payment_returns_404(self):
        from bson import ObjectId

        response = self.client.post(f"/admin/payments/{ObjectId()}/verify",
                                    data={"status": "diterima"})
        self.assertEqual(response.status_code, 404)


class AttendancePageTests(PageTestCase):
    def test_events_with_missing_check_ins_lead_the_list(self):
        response = self.client.get("/admin/attendance")
        self.assertEqual(response.status_code, 200)
        rendered = cards(response.get_data(as_text=True))

        self.assertEqual([card["title"] for card in rendered],
                         ["Seminar Antrean", "Webinar Tanpa Bukti", "Konferensi Selesai"])
        self.assertEqual([card["state"] for card in rendered], ["queue", "queue", "done"])
        self.assertTrue(rendered[0]["open"])
        self.assertTrue(rendered[1]["open"], "antrean check-in juga terbuka default")
        self.assertFalse(rendered[2]["open"])

    def test_waiting_counts_and_pills(self):
        body = self.client.get("/admin/attendance").get_data(as_text=True)
        self.assertEqual(tab_counts(body), [("all", "3"), ("queue", "2"), ("done", "1")])
        self.assertEqual([card["pill"] for card in cards(body)],
                         ["3 belum check-in", "1 belum check-in", "Semua hadir"])

    def test_check_in_column_shows_human_readable_time(self):
        body = self.client.get("/admin/attendance").get_data(as_text=True)
        self.assertIn(waktu_lokal(datetime(2026, 12, 20, 7, 33)), body)
        self.assertNotIn("UTC", body)
        self.assertIn("Sudah hadir", body)

    def test_no_translation_keys_leak_in_english(self):
        english = self.harness.client(self.admin, lang="en").get("/admin/attendance")
        self.assertEqual(english.status_code, 200)
        body = english.get_data(as_text=True)
        self.assertIn("Attendance", body)
        self.assertIn("Not checked in", body)
        self.assertIn("All present", body)
        self.assertEqual(raw_i18n_keys(body), [])

    def test_check_in_is_idempotent(self):
        first = self.client.post(f"/admin/attendance/{self.ids['reg1']}",
                                 data={"back": "/admin/attendance"}, follow_redirects=True)
        self.assertIn("Check-in berhasil dicatat.", first.get_data(as_text=True))
        self.assertEqual(len(self.harness.db("attendance").records), 2)

        second = self.client.post(f"/admin/attendance/{self.ids['reg1']}",
                                  data={"back": "/admin/attendance"}, follow_redirects=True)
        self.assertIn("Check-in sudah tercatat sebelumnya.", second.get_data(as_text=True))
        self.assertEqual(len(self.harness.db("attendance").records), 2)

        body = second.get_data(as_text=True)
        self.assertIn("2 belum check-in", body)

    def test_check_in_rejects_non_accepted_registration(self):
        registration = self.harness.db("registrations").find_one({"_id": self.ids["reg2"]})
        registration["status"] = "menunggu"
        self.harness.db("registrations").replace_one({"_id": registration["_id"]}, registration)

        response = self.client.post(f"/admin/attendance/{self.ids['reg2']}",
                                    data={"back": "/admin/attendance"}, follow_redirects=True)
        self.assertIn("Peserta belum diterima", response.get_data(as_text=True))
        self.assertEqual(len(self.harness.db("attendance").records), 1)


class RegistrationsPageTests(PageTestCase):
    def test_pending_registrations_lead_and_are_open(self):
        response = self.client.get("/admin/registrations")
        self.assertEqual(response.status_code, 200)
        rendered = cards(response.get_data(as_text=True))

        self.assertEqual([card["title"] for card in rendered],
                         ["Konferensi Selesai", "Seminar Antrean", "Webinar Tanpa Bukti"])
        self.assertEqual([card["state"] for card in rendered], ["queue", "done", "done"])
        self.assertTrue(rendered[0]["open"], "kegiatan yang menunggu verifikasi harus terbuka")
        self.assertFalse(rendered[1]["open"])
        self.assertFalse(rendered[2]["open"])

    def test_header_tabs_and_pills_state_the_queue_in_words(self):
        body = self.client.get("/admin/registrations").get_data(as_text=True)
        self.assertEqual(tab_counts(body), [("all", "3"), ("queue", "1"), ("done", "2")])
        self.assertEqual([card["pill"] for card in cards(body)],
                         ["1 menunggu", "Semua ditinjau", "Semua ditinjau"])

    def test_metadata_and_dates_are_human_readable(self):
        body = self.client.get("/admin/registrations").get_data(as_text=True)
        self.assertIn('<time datetime="2026-12-20">20 Desember 2026</time>', body)
        self.assertIn(waktu_lokal(datetime(2026, 12, 6, 8, 0)), body)
        self.assertNotIn("2026-12-06 08:00", body)

    def test_no_translation_keys_leak_in_both_languages(self):
        body = self.client.get("/admin/registrations").get_data(as_text=True)
        self.assertEqual(raw_i18n_keys(body), [])

        english = self.harness.client(self.admin, lang="en").get("/admin/registrations")
        english_body = english.get_data(as_text=True)
        self.assertIn("Registrations", english_body)
        self.assertIn("Needs review", english_body)
        self.assertIn("All reviewed", english_body)
        self.assertEqual(raw_i18n_keys(english_body), [])

    def test_approving_a_registration_updates_status_and_clears_the_queue(self):
        response = self.client.post(
            f"/admin/registrations/{self.ids['reg6']}/status",
            data={"status": "diterima", "back": "/admin/registrations"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/admin/registrations"))
        self.assertEqual(self.harness.record("registrations", self.ids["reg6"])["status"], "diterima")

        follow = self.client.get("/admin/registrations").get_data(as_text=True)
        self.assertIn("Status pendaftaran diperbarui.", follow)
        self.assertEqual(tab_counts(follow), [("all", "3"), ("queue", "0"), ("done", "3")])
        self.assertNotIn("1 menunggu", follow)

    def test_invalid_status_is_rejected_without_touching_data(self):
        self.client.post(f"/admin/registrations/{self.ids['reg6']}/status",
                         data={"status": "entah"})
        self.assertEqual(self.harness.record("registrations", self.ids["reg6"])["status"], "menunggu")

    def test_rejecting_a_registration_keeps_the_row_in_place(self):
        self.client.post(f"/admin/registrations/{self.ids['reg6']}/status",
                         data={"status": "ditolak", "back": "/admin/registrations"})
        self.assertEqual(self.harness.record("registrations", self.ids["reg6"])["status"], "ditolak")
        body = self.client.get("/admin/registrations").get_data(as_text=True)
        self.assertIn("Ditolak", body)


class AccessControlTests(PageTestCase):
    def test_participant_cannot_open_admin_pages(self):
        participant = self.harness.db("users").find_one({"_id": self.ids["peserta1"]})
        client = self.harness.client(participant)
        for url in ("/admin/payments", "/admin/attendance"):
            self.assertEqual(client.get(url).status_code, 403)

    def test_anonymous_user_is_redirected_to_login(self):
        client = self.harness.client()
        response = client.get("/admin/payments")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])


class SmokeTests(unittest.TestCase):
    """Semua halaman GET utama harus tetap 200, termasuk saat database kosong."""

    def setUp(self):
        self.harness = Harness({})
        self.admin = {"_id": __import__("bson").ObjectId(), "nama": "Admin", "email": "a@b.test",
                      "password_hash": "x", "role": "admin"}
        self.participant = {"_id": __import__("bson").ObjectId(), "nama": "Peserta",
                            "email": "p@b.test", "password_hash": "x", "role": "peserta"}
        self.harness.db("users").records.extend([self.admin, self.participant])

    def tearDown(self):
        self.harness.stop()

    def test_admin_pages_render_with_empty_database(self):
        client = self.harness.client(self.admin)
        for url in ADMIN_PAGES + ("/admin/dashboard",):
            with self.subTest(url=url):
                response = client.get(url, follow_redirects=True)
                self.assertEqual(response.status_code, 200)

    def test_participant_pages_render_with_empty_database(self):
        client = self.harness.client(self.participant)
        for url in PARTICIPANT_PAGES:
            with self.subTest(url=url):
                response = client.get(url, follow_redirects=True)
                self.assertEqual(response.status_code, 200)


class DemoDataPagesTests(PageTestCase):
    def test_admin_pages_render_with_sample_data(self):
        for url in ADMIN_PAGES:
            with self.subTest(url=url):
                response = self.client.get(url, follow_redirects=True)
                self.assertEqual(response.status_code, 200)

    def test_participant_pages_render_with_sample_data(self):
        participant = self.harness.db("users").find_one({"_id": self.ids["peserta1"]})
        client = self.harness.client(participant)
        for url in PARTICIPANT_PAGES:
            with self.subTest(url=url):
                response = client.get(url, follow_redirects=True)
                self.assertEqual(response.status_code, 200)

    def test_language_switch_keeps_working(self):
        response = self.client.get("/lang/en", headers={"Referer": "/admin/payments"},
                                   follow_redirects=True)
        self.assertIn("Payment verification", response.get_data(as_text=True))
        response = self.client.get("/lang/id", headers={"Referer": "/admin/payments"},
                                   follow_redirects=True)
        self.assertIn("Verifikasi pembayaran", response.get_data(as_text=True))


class PeopleRosterTests(PageTestCase):
    """Halaman "Kelola narasumber dan panitia": daftar, pencarian, dan ubah data."""

    def setUp(self):
        super().setUp()
        self.event_id = self.ids["event_queue"]
        self.url = f"/admin/events/{self.event_id}/people"
        self.committees = self.harness.db("committees")
        self.committee_id = self.committees.insert_one(
            {"event_id": self.event_id, "nama": "Dr. Rina Kartikasari", "jabatan": "Ketua Panitia"}
        ).inserted_id

    def page(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_roster_lists_committee_with_position_and_actions(self):
        html = self.page()
        self.assertIn("Dr. Rina Kartikasari", html)
        self.assertIn("Ketua Panitia", html)
        self.assertIn(f"data-action=\"{self.url.replace('/people', '')}/committee/{self.committee_id}/edit\"", html)
        self.assertIn(f"/committee/{self.committee_id}/delete", html)

    def test_search_filters_on_name_and_position(self):
        html = self.page()
        self.assertIn('data-roster-search="committee"', html)
        self.assertIn('data-search="dr. rina kartikasari ketua panitia"', html)
        self.assertIn('data-roster-none="committee"', html)

    def test_initials_skip_academic_titles(self):
        from routes.master import _inisial
        self.assertEqual(_inisial("Dr. Rina Kartikasari"), "RK")
        self.assertEqual(_inisial("Budi Santoso, M.Kom."), "BS")
        self.assertEqual(_inisial("Siti"), "S")

    def test_adding_a_member_returns_to_roster_with_notice(self):
        response = self.client.post(f"/admin/events/{self.event_id}/committee",
                                    data={"nama": "Andi Prasetyo", "jabatan": "Koordinator Acara"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith(self.url))
        self.assertIn("Andi Prasetyo", self.page())

    def test_editing_a_member_updates_name_and_position(self):
        response = self.client.post(
            f"/admin/events/{self.event_id}/committee/{self.committee_id}/edit",
            data={"nama": "Rina Kartikasari", "jabatan": "Penanggung Jawab"})
        self.assertEqual(response.status_code, 302)
        record = self.committees.find_one({"_id": self.committee_id})
        self.assertEqual((record["nama"], record["jabatan"]), ("Rina Kartikasari", "Penanggung Jawab"))

    def test_editing_requires_name_and_position(self):
        response = self.client.post(
            f"/admin/events/{self.event_id}/committee/{self.committee_id}/edit",
            data={"nama": "  ", "jabatan": "Ketua Panitia"})
        self.assertEqual(response.status_code, 302)
        record = self.committees.find_one({"_id": self.committee_id})
        self.assertEqual(record["nama"], "Dr. Rina Kartikasari")

    def test_deleting_a_member_removes_it_from_the_roster(self):
        response = self.client.post(
            f"/admin/events/{self.event_id}/committee/{self.committee_id}/delete")
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.committees.find_one({"_id": self.committee_id}))
        self.assertNotIn("Dr. Rina Kartikasari", self.page())

    def test_empty_roster_offers_one_way_in(self):
        self.committees.delete_many({"event_id": self.event_id})
        html = self.page()
        self.assertIn("Belum ada panitia", html)
        self.assertEqual(html.count("href=\"#float-add-committee\""), 1)


if __name__ == "__main__":
    unittest.main()
