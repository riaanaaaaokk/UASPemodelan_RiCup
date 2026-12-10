"""End-to-end test di browser sungguhan (Playwright/Chromium).

Aplikasi Flask dijalankan di port acak dalam proses tes dengan basis data tiruan,
lalu perilaku JavaScript (filter tab, akordeon, form verifikasi/check-in) diuji
seperti yang dialami admin. Dilewati otomatis bila Playwright tidak terpasang.
"""
import logging
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
import threading
import unittest

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from flask.sessions import SecureCookieSessionInterface
from werkzeug.serving import make_server

import app as app_module
from routes.master import PHOTO_DIR
from tests.support import Harness, demo_data

from PIL import Image

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - lingkungan tanpa Playwright
    sync_playwright = None

SKIP_REASON = "Playwright belum terpasang (pip install playwright && playwright install chromium)"


@unittest.skipUnless(sync_playwright, SKIP_REASON)
class BrowserTestCase(unittest.TestCase):
    """Satu server + satu browser untuk seluruh kelas, DB tiruan baru per tes."""

    @classmethod
    def setUpClass(cls):
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        cls.server = make_server("127.0.0.1", 0, app_module.app, threaded=True)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.thread.join(timeout=5)

    def setUp(self):
        collections, self.ids = demo_data()
        self.harness = Harness(collections)

        self.sign_in(self.ids["admin"])

    def sign_in(self, user_id=None, lang=None, viewport=(1440, 900)):
        if getattr(self, "context", None) is not None:
            self.context.close()
        self.context = self.browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]})
        if user_id is not None:
            payload = {"_user_id": str(user_id), "_fresh": True}
            if lang:
                payload["lang"] = lang
            serializer = SecureCookieSessionInterface().get_signing_serializer(app_module.app)
            self.context.add_cookies([{
                "name": "session", "value": serializer.dumps(payload),
                "domain": "127.0.0.1", "path": "/",
            }])
        self.page = self.context.new_page()
        self.page.set_default_timeout(10000)

    def tearDown(self):
        self.context.close()
        self.harness.stop()

    # -- pembantu -----------------------------------------------------------
    def open_page(self, path):
        self.page.goto(self.base_url + path)
        self.page.wait_for_load_state("networkidle")

    def visible_titles(self):
        return self.page.eval_on_selector_all(
            "[data-board-state]:not([hidden]) .event-accordion__title",
            "nodes => nodes.map(node => node.textContent.trim())",
        )

    def active_tab(self):
        return self.page.eval_on_selector(
            '[data-board-filter][aria-pressed="true"]',
            "node => node.getAttribute('data-board-filter')",
        )

    def press(self, selector):
        self.page.click(selector)
        self.page.wait_for_load_state("networkidle")


class PaymentsBrowserTests(BrowserTestCase):
    def test_board_filter_shows_only_matching_events(self):
        self.open_page("/admin/payments")
        self.assertEqual(len(self.visible_titles()), 3)
        self.assertEqual(self.active_tab(), "all")

        self.press('[data-board-filter="queue"]')
        self.assertEqual(self.visible_titles(), ["Seminar Antrean"])
        self.assertEqual(self.active_tab(), "queue")

        self.press('[data-board-filter="done"]')
        self.assertEqual(self.visible_titles(), ["Konferensi Selesai", "Webinar Tanpa Bukti"])
        self.assertEqual(self.active_tab(), "done")

        self.press('[data-board-filter="all"]')
        self.assertEqual(len(self.visible_titles()), 3)

    def test_queue_events_are_open_and_filters_open_the_top_card(self):
        self.open_page("/admin/payments")
        first = self.page.locator("[data-board-state]").first
        self.assertTrue(first.evaluate("node => node.open"))

        # Pindah ke kegiatan selesai: kartu teratas otomatis dibuka agar tidak kosong.
        self.press('[data-board-filter="done"]')
        top_done = self.page.locator('[data-board-state="done"]').first
        self.assertTrue(top_done.evaluate("node => node.open"))

    def test_row_status_tab_shows_empty_message(self):
        self.open_page("/admin/payments")
        rows = self.page.locator('[data-board-state="queue"] tbody tr[data-status]')
        self.assertEqual(rows.count(), 3)

        self.press('[data-board-state="queue"] [data-status-filter="ditolak"]')
        self.assertEqual(self.page.locator(
            '[data-board-state="queue"] tbody [data-filter-empty]').is_visible(), True)
        for index in range(rows.count()):
            self.assertFalse(rows.nth(index).is_visible())

        self.press('[data-board-state="queue"] [data-status-filter="all"]')
        self.assertEqual(self.page.locator(
            '[data-board-state="queue"] tbody [data-filter-empty]').is_visible(), False)
        self.assertTrue(rows.first.is_visible())

    def test_keyboard_can_change_filter_tab(self):
        self.open_page("/admin/payments")
        self.page.focus('[data-board-filter="queue"]')
        self.page.keyboard.press("Enter")
        self.assertEqual(self.active_tab(), "queue")
        self.assertEqual(self.visible_titles(), ["Seminar Antrean"])

    def test_verifying_a_payment_updates_pill_and_database(self):
        self.open_page("/admin/payments")
        self.page.click('[data-board-state="queue"] .row-menu__trigger')
        self.assertTrue(self.page.locator('[data-board-state="queue"] .row-menu').first.evaluate(
            "node => node.open"))

        self.page.click('[data-board-state="queue"] .row-menu__panel button[value="diterima"]')
        self.page.wait_for_load_state("networkidle")

        self.assertIn("Status pembayaran diperbarui.",
                      self.page.locator(".flash").inner_text())
        self.assertEqual(
            self.page.locator('[data-board-state="queue"] .event-accordion__badges').inner_text().strip(),
            "1 perlu verifikasi",
        )
        self.assertEqual(self.harness.record("payments", self.ids["pay1"])["status"], "diterima")

    def test_accordion_can_be_collapsed_and_reopened(self):
        self.open_page("/admin/payments")
        details = self.page.locator("[data-board-state]").first
        details.locator(".event-accordion__summary").click()
        self.assertFalse(details.evaluate("node => node.open"))
        details.locator(".event-accordion__summary").click()
        self.assertTrue(details.evaluate("node => node.open"))

    def test_mobile_layout_keeps_pill_visible_without_horizontal_scroll(self):
        self.sign_in(self.ids["admin"], viewport=(390, 844))
        self.open_page("/admin/payments")

        self.assertFalse(self.page.evaluate(
            "() => document.documentElement.scrollWidth > window.innerWidth + 1"))
        title_box = self.page.locator("[data-board-state] .event-accordion__title").first.bounding_box()
        pill_box = self.page.locator("[data-board-state] .event-accordion__badges").first.bounding_box()
        self.assertGreater(pill_box["y"], title_box["y"],
                           "di layar sempit lencana turun ke barisnya sendiri")


class AttendanceBrowserTests(BrowserTestCase):
    def test_board_filter_follows_check_in_state(self):
        self.open_page("/admin/attendance")
        self.assertEqual(self.visible_titles(),
                         ["Seminar Antrean", "Webinar Tanpa Bukti", "Konferensi Selesai"])

        self.press('[data-board-filter="queue"]')
        self.assertEqual(self.visible_titles(), ["Seminar Antrean", "Webinar Tanpa Bukti"])

        self.press('[data-board-filter="done"]')
        self.assertEqual(self.visible_titles(), ["Konferensi Selesai"])
        self.assertTrue(self.page.locator('[data-board-state="done"]').first.evaluate(
            "node => node.open"))

    def test_check_in_action_updates_page_and_database(self):
        self.open_page("/admin/attendance")
        self.assertEqual(
            self.page.locator('[data-board-state="queue"] .event-accordion__badges').first
            .inner_text().strip(),
            "3 belum check-in",
        )

        self.page.locator('[data-board-state="queue"] tbody form button').first.click()
        self.page.wait_for_load_state("networkidle")

        self.assertIn("Check-in berhasil dicatat.", self.page.locator(".flash").inner_text())
        self.assertEqual(
            self.page.locator('[data-board-state="queue"] .event-accordion__badges').first
            .inner_text().strip(),
            "2 belum check-in",
        )
        self.assertEqual(len(self.harness.db("attendance").records), 2)
        self.assertEqual(
            self.page.locator('[data-board-state="queue"] .badge--success').count(),
            1,
        )

    def test_checked_in_row_no_longer_offers_check_in(self):
        self.open_page("/admin/attendance")
        group = self.page.locator('[data-board-state="queue"]').first
        self.assertEqual(group.locator("tbody form").count(), 3)

        group.locator("tbody form button").first.click()
        self.page.wait_for_load_state("networkidle")

        # Satu baris berpindah ke "Sudah hadir": form berkurang, waktu check-in muncul.
        self.assertEqual(group.locator("tbody form").count(), 2)
        self.assertEqual(group.locator("tbody .badge--success").count(), 1)
        self.assertRegex(
            group.locator("tbody .badge--success").first
            .locator("xpath=following-sibling::span[1]").inner_text().strip(),
            r"^\d{1,2} \w+ \d{4}, \d{2}:\d{2}$")

    def test_english_mode_in_browser(self):
        self.sign_in(self.ids["admin"], lang="en")
        self.open_page("/admin/payments")

        self.assertEqual(self.page.locator("h1").inner_text(), "Payment verification")
        self.assertEqual(
            " ".join(self.page.locator('[data-board-filter="queue"]').inner_text().split()),
            "Needs review 1",
        )
        self.assertEqual(
            self.page.locator('[data-board-state="queue"] .event-accordion__badges').inner_text().strip(),
            "2 to review",
        )


class RegistrationsBrowserTests(BrowserTestCase):
    def test_board_filter_and_auto_open(self):
        self.open_page("/admin/registrations")
        self.assertEqual(self.visible_titles(),
                         ["Konferensi Selesai", "Seminar Antrean", "Webinar Tanpa Bukti"])
        self.assertTrue(self.page.locator("[data-board-state]").first.evaluate("node => node.open"))

        self.press('[data-board-filter="queue"]')
        self.assertEqual(self.visible_titles(), ["Konferensi Selesai"])
        self.assertEqual(self.active_tab(), "queue")

        self.press('[data-board-filter="done"]')
        self.assertEqual(self.visible_titles(), ["Seminar Antrean", "Webinar Tanpa Bukti"])
        self.assertTrue(self.page.locator('[data-board-state="done"]').first.evaluate(
            "node => node.open"))

    def test_approving_a_registration_updates_pill_and_database(self):
        self.open_page("/admin/registrations")
        group = self.page.locator('[data-board-state="queue"]').first
        self.assertEqual(group.locator(".event-accordion__badges").inner_text().strip(),
                         "1 menunggu")

        group.locator('tbody form button:has-text("Setujui pendaftaran")').first.click()
        self.page.wait_for_load_state("networkidle")

        self.assertIn("Status pendaftaran diperbarui.", self.page.locator(".flash").inner_text())
        self.assertEqual(self.harness.record("registrations", self.ids["reg6"])["status"],
                         "diterima")
        self.assertEqual(
            " ".join(self.page.locator('[data-board-filter="queue"]').inner_text().split()),
            "Perlu verifikasi 0",
        )

    def test_row_filter_shows_empty_message(self):
        self.open_page("/admin/registrations")
        self.press('[data-board-state="queue"] [data-status-filter="ditolak"]')
        self.assertTrue(self.page.locator(
            '[data-board-state="queue"] tbody [data-filter-empty]').is_visible())
        self.press('[data-board-state="queue"] [data-status-filter="all"]')
        self.assertFalse(self.page.locator(
            '[data-board-state="queue"] tbody [data-filter-empty]').is_visible())


class InterfaceBehaviourTests(BrowserTestCase):
    def test_mobile_sidebar_opens_and_closes_with_overlay(self):
        self.sign_in(self.ids["admin"], viewport=(390, 844))
        self.open_page("/admin/payments")

        toggle = self.page.locator("#sidebar-toggle")
        self.assertEqual(toggle.get_attribute("aria-expanded"), "false")

        toggle.click()
        self.assertTrue(self.page.locator("#app-sidebar").evaluate(
            "node => node.classList.contains('is-open')"))
        self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
        self.assertTrue(self.page.locator("#sidebar-overlay").is_visible())

        # Klik di area overlay yang tidak tertutup panel sidebar.
        self.page.mouse.click(370, 500)
        self.assertFalse(self.page.locator("#app-sidebar").evaluate(
            "node => node.classList.contains('is-open')"))
        self.assertEqual(toggle.get_attribute("aria-expanded"), "false")

    def test_notification_menu_closes_on_outside_click_and_escape(self):
        self.open_page("/admin/payments")
        menu = self.page.locator("details.notification-menu")
        menu.locator("summary").click()
        self.assertTrue(menu.evaluate("node => node.open"))

        self.page.locator("h1").click()
        self.assertFalse(menu.evaluate("node => node.open"))

        menu.locator("summary").click()
        self.assertTrue(menu.evaluate("node => node.open"))
        self.page.keyboard.press("Escape")
        self.assertFalse(menu.evaluate("node => node.open"))

    def test_copy_link_button_writes_to_clipboard(self):
        # Kegiatan webinar bertautan harus berstatus "akan datang" agar kartunya tampil.
        event = self.harness.db("events").find_one({"_id": self.ids["event_empty"]})
        event["tanggal"] = "2027-01-15"
        self.harness.db("events").replace_one({"_id": event["_id"]}, event)

        self.sign_in(self.ids["peserta2"])
        self.context.grant_permissions(["clipboard-read", "clipboard-write"],
                                       origin=self.base_url)
        self.open_page("/")

        # Kartu kegiatan di beranda peserta berupa akordeon; buka dulu panelnya.
        self.page.eval_on_selector(
            ".copy-btn", "node => { const panel = node.closest('details'); if (panel) panel.open = true; }")
        button = self.page.locator(".copy-btn").first
        copied_value = button.get_attribute("data-copy")
        self.assertTrue(copied_value.startswith("http"))

        button.click()
        # Penyalinan berjalan asinkron; tunggu statusnya terisi.
        self.page.wait_for_function(
            "() => document.querySelector('.copy-status').textContent.trim() !== ''")
        self.assertEqual(self.page.locator(".copy-status").first.inner_text().strip(),
                         "Tautan disalin.")
        self.assertEqual(self.page.evaluate("() => navigator.clipboard.readText()"),
                         copied_value)

    def test_scroll_reveal_sections_become_visible(self):
        self.sign_in()  # tamu: halaman etalase publik
        self.open_page("/")
        self.assertTrue(self.page.evaluate(
            "() => document.documentElement.classList.contains('reveal-ready')"))

        hero = self.page.locator(".scroll-reveal").first
        self.assertTrue(hero.evaluate("node => node.classList.contains('is-visible')"))

        last = self.page.locator(".scroll-reveal").last
        last.scroll_into_view_if_needed()
        self.page.wait_for_function(
            "() => document.querySelectorAll('.scroll-reveal:last-of-type')[0]"
            "?.classList.contains('is-visible') === true")
        self.assertTrue(last.evaluate("node => node.classList.contains('is-visible')"))


class AdminFormBrowserTests(BrowserTestCase):
    def test_admin_creates_an_event_through_the_form(self):
        self.open_page("/admin/events/new")
        self.page.fill('input[name="judul"]', "Seminar Uji Formulir")
        self.page.fill('input[name="tanggal"]', "2027-02-10")
        self.page.fill('input[name="lokasi"]', "Aula Uji")
        self.page.fill('input[name="waktu_mulai"]', "09:00")
        self.page.fill('input[name="waktu_selesai"]', "11:00")
        self.page.fill('input[name="biaya"]', "0")
        self.page.click('form .form__actions button')
        self.page.wait_for_load_state("networkidle")

        created = self.harness.db("events").find_one({"judul": "Seminar Uji Formulir"})
        self.assertIsNotNone(created)
        self.assertEqual(created["tanggal"], "2027-02-10")
        self.assertEqual(created["waktu_mulai"], "09:00")
        self.assertIsInstance(created["created_at"], datetime)
        self.assertIn("Seminar Uji Formulir",
                      self.page.locator("main").inner_text())

    def test_admin_edits_an_existing_event(self):
        self.open_page(f"/admin/events/{self.ids['event_queue']}/edit")
        self.page.fill('input[name="judul"]', "Seminar Antrean (diubah)")
        self.page.click('form .form__actions button')
        self.page.wait_for_load_state("networkidle")

        self.assertEqual(
            self.harness.record("events", self.ids["event_queue"])["judul"],
            "Seminar Antrean (diubah)")

    def test_invalid_form_shows_validation_error(self):
        self.open_page("/admin/events/new")
        self.page.fill('input[name="judul"]', "Tanpa tanggal")
        # biarkan tanggal kosong; browser memblokir submit karena required
        self.assertFalse(self.page.locator('input[name="tanggal"]').evaluate(
            "node => node.checkValidity()"))


class ParticipantFlowBrowserTests(BrowserTestCase):
    def test_participant_registers_from_the_event_page(self):
        self.sign_in(self.ids["peserta4"])
        self.open_page(f"/events/{self.ids['event_queue']}")

        self.page.locator('form.event-registration button').click()
        self.page.wait_for_load_state("networkidle")

        registration = self.harness.db("registrations").find_one(
            {"user_id": self.ids["peserta4"]})
        self.assertIsNotNone(registration)
        self.assertEqual(registration["status"], "menunggu")
        self.assertIsInstance(registration["tanggal_daftar"], datetime)
        self.assertIn("Pendaftaran berhasil", self.page.locator(".flash").inner_text())

    def test_participant_submits_a_review(self):
        self.sign_in(self.ids["peserta1"])
        self.open_page(f"/events/{self.ids['event_done']}")

        self.page.select_option('form[action$="/reviews"] select[name="rating"]', "5")
        self.page.fill('form[action$="/reviews"] textarea[name="komentar"]',
                       "Materi jelas dan runtut.")
        self.page.click('form[action$="/reviews"] button')
        self.page.wait_for_load_state("networkidle")

        review = self.harness.db("reviews").find_one(
            {"user_id": self.ids["peserta1"], "event_id": self.ids["event_done"]})
        self.assertEqual(review["rating"], 5)
        self.assertEqual(review["komentar"], "Materi jelas dan runtut.")
        self.assertIsInstance(review["tanggal"], datetime)
        self.assertIn("Materi jelas dan runtut.", self.page.locator("main").inner_text())


class NotificationsBrowserTests(BrowserTestCase):
    def test_mark_all_notifications_as_read(self):
        from datetime import datetime

        self.harness.db("notifications").insert_one({
            "_id": __import__("bson").ObjectId(), "user_id": self.ids["admin"],
            "judul": "Pemberitahuan uji", "pesan": "Ada pembaruan kegiatan.",
            "kind": "other", "dibaca": False, "tanggal": datetime(2026, 12, 9, 3, 0),
        })
        self.open_page("/notifications")
        self.assertIn("Belum dibaca", self.page.locator("main").inner_text())

        self.page.locator('form[action$="/notifications/read-all"] button').click()
        self.page.wait_for_load_state("networkidle")

        self.assertEqual(self.harness.db("notifications").count_documents(
            {"user_id": self.ids["admin"], "dibaca": False}), 0)
        self.assertNotIn("Belum dibaca", self.page.locator("main").inner_text())


class QualityBrowserTests(BrowserTestCase):
    """Kebersihan teknis: tanpa error konsol, tanpa permintaan gagal, struktur dasar a11y."""

    PAGES = ("/admin/payments", "/admin/attendance", "/admin/registrations", "/events")

    def test_pages_have_no_console_errors_or_failed_requests(self):
        for url in self.PAGES:
            with self.subTest(url=url):
                context = self.browser.new_context(viewport={"width": 1440, "height": 900})
                serializer = SecureCookieSessionInterface().get_signing_serializer(app_module.app)
                context.add_cookies([{
                    "name": "session",
                    "value": serializer.dumps({"_user_id": str(self.ids["admin"]), "_fresh": True}),
                    "domain": "127.0.0.1", "path": "/",
                }])
                page = context.new_page()
                errors, failed = [], []
                page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.on("requestfailed", lambda request: failed.append(request.url))
                response = page.goto(self.base_url + url)
                page.wait_for_load_state("networkidle")
                try:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(errors, [])
                    self.assertEqual(failed, [])
                finally:
                    context.close()

    def test_static_assets_are_versioned(self):
        self.open_page("/admin/payments")
        html = self.page.content()
        self.assertRegex(html, r"style\.css\?v=\d+")
        self.assertRegex(html, r"app\.js\?v=\d+")

    def test_basic_accessibility_structure(self):
        self.open_page("/admin/payments")
        report = self.page.evaluate("""() => {
          const imagesWithoutAlt = [...document.querySelectorAll('img')]
            .filter(img => !img.hasAttribute('alt')).length;
          const unlabeled = [...document.querySelectorAll('input, select, textarea')]
            .filter(el => {
              if (el.type === 'hidden') return false;
              if (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby')) return false;
              return !el.closest('label') && !el.id;
            }).length;
          const emptyButtons = [...document.querySelectorAll('button')]
            .filter(btn => !(btn.textContent.trim() || btn.getAttribute('aria-label'))).length;
          return {
            headings: document.querySelectorAll('h1').length,
            main: document.querySelectorAll('main').length,
            imagesWithoutAlt, unlabeled, emptyButtons,
            lang: document.documentElement.lang,
            hasSkipLink: !!document.querySelector('.skip-link'),
          };
        }""")
        self.assertEqual(report["headings"], 1)
        self.assertEqual(report["main"], 1)
        self.assertEqual(report["imagesWithoutAlt"], 0)
        self.assertEqual(report["unlabeled"], 0)
        self.assertEqual(report["emptyButtons"], 0)
        self.assertTrue(report["lang"])
        self.assertTrue(report["hasSkipLink"])


class SpeakerPhotoCropBrowserTests(BrowserTestCase):
    """Form narasumber: pratinjau gambar, penyesuaian bingkai, dan hasil kiriman."""

    def make_image(self):
        directory = Path(tempfile.mkdtemp())
        path = directory / "narasumber.png"
        image = Image.new("RGB", (1200, 800), (210, 40, 40))
        image.paste((30, 60, 210), (720, 0, 1200, 800))
        image.save(path)
        self.addCleanup(lambda: self._cleanup_directory(directory))
        return path

    @staticmethod
    def _cleanup_directory(directory):
        if directory.exists():
            shutil.rmtree(directory, ignore_errors=True)

    def test_crop_preview_follows_the_file_and_is_submitted(self):
        self.open_page("/admin/speakers/new")
        widget = self.page.locator("[data-crop-widget]")
        self.assertFalse(widget.is_visible())
        self.assertTrue(self.page.locator("[data-crop-empty]").is_visible())

        self.page.set_input_files("[data-crop-input]", self.make_image())
        self.page.wait_for_selector("[data-crop-widget]:not([hidden])", state="visible")
        self.assertTrue(widget.is_visible())
        self.assertFalse(self.page.locator("[data-crop-empty]").is_visible())

        colours = self.page.eval_on_selector("[data-crop-canvas]", """node => {
          const data = node.getContext('2d').getImageData(0, 0, node.width, node.height).data;
          const seen = new Set();
          for (let i = 0; i < data.length; i += 4000) {
            seen.add(`${data[i]},${data[i + 1]},${data[i + 2]}`);
          }
          return seen.size;
        }""")
        self.assertGreater(colours, 1, "kanvas pratinjau tidak menggambar gambar")

        self.page.locator("[data-crop-zoom]").fill("300")
        stage = self.page.locator("[data-crop-stage]")
        box = stage.bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + box["width"] * 1.6, box["y"] + box["height"] / 2, steps=8)
        self.page.mouse.up()

        self.page.fill('input[name="nama"]', "Narasumber Potong")
        self.page.fill('input[name="institusi"]', "FST")
        self.page.click('button[type="submit"]')
        self.page.wait_for_url(lambda url: url.split("?")[0].endswith("/admin/speakers"))
        self.assertEqual(self.page.url, self.base_url + "/admin/speakers")

        speaker = self.harness.db("speakers").find_one({"nama": "Narasumber Potong"})
        self.assertIsNotNone(speaker)
        self.assertTrue(speaker["foto"].endswith(".jpg"))
        stored = PHOTO_DIR / speaker["foto"]
        self.addCleanup(stored.unlink, missing_ok=True)
        with Image.open(stored) as saved:
            self.assertEqual(saved.size, (800, 800))
            red, _, blue = saved.convert("RGB").getpixel((400, 400))
        self.assertGreater(red, blue, "posisi potongan tidak mengikuti geseran pengguna")

    def test_non_image_file_is_rejected_by_the_chooser(self):
        self.open_page("/admin/speakers/new")
        directory = Path(tempfile.mkdtemp())
        self.addCleanup(self._cleanup_directory, directory)
        document = directory / "catatan.txt"
        document.write_text("bukan gambar", encoding="utf-8")

        self.assertEqual(
            self.page.get_attribute("[data-crop-input]", "accept"),
            ".jpg,.jpeg,.png,image/jpeg,image/png",
        )

        dialogs = []
        self.page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.accept()))
        self.page.set_input_files("[data-crop-input]", document)
        self.page.wait_for_timeout(300)

        self.assertEqual(dialogs, ["Pilih berkas gambar JPG atau PNG."])
        self.assertFalse(self.page.locator("[data-crop-widget]").is_visible())
        self.assertTrue(self.page.locator("[data-crop-empty]").is_visible())
        self.assertEqual(self.page.locator("[data-crop-filename]").text_content(),
                         "Belum ada gambar dipilih")
        self.assertEqual(self.page.locator("[data-crop-input]").evaluate("node => node.files.length"), 0)


if __name__ == "__main__":
    unittest.main()
