"""Tests for account password recovery."""
import unittest
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from unittest.mock import patch

from werkzeug.security import check_password_hash

from tests.support import Harness


class PasswordResetTests(unittest.TestCase):
    def setUp(self):
        self.user = {"_id": ObjectId(), "nama": "Test User", "email": "user@example.test",
                     "password_hash": "old-hash", "role": "peserta"}
        self.harness = Harness({"users": [self.user]})
        self.client = self.harness.client()

    def tearDown(self):
        self.harness.stop()

    def test_forgot_page_and_login_link_render(self):
        response = self.client.get("/forgot-password")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Atur ulang password".encode(), response.data)
        login = self.client.get("/login")
        self.assertIn(b"Lupa password? Klik di sini", login.data)

    def test_unknown_email_has_same_generic_response(self):
        response = self.client.post("/forgot-password", data={"email": "missing@example.test"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("Jika email tersebut terdaftar".encode(), self.client.get("/forgot-password").data)

    @patch("routes.auth._send_reset_email", return_value=True)
    def test_token_is_single_use_and_password_changes(self, _send_email):
        self.client.post("/forgot-password", data={"email": self.user["email"]})
        stored = self.harness.db("users").find_one({"email": self.user["email"]})
        token = stored["password_reset_token"]
        response = self.client.post(f"/reset-password/{token}", data={
            "password": "new-secure-password", "password_confirmation": "new-secure-password"})
        self.assertEqual(response.status_code, 302)
        updated = self.harness.db("users").find_one({"email": self.user["email"]})
        self.assertTrue(check_password_hash(updated["password_hash"], "new-secure-password"))
        self.assertNotIn("password_reset_token", updated)
        self.assertEqual(self.client.get(f"/reset-password/{token}").status_code, 302)

    @patch("routes.auth._send_reset_email", return_value=True)
    def test_rejects_short_or_mismatched_password(self, _send_email):
        self.client.post("/forgot-password", data={"email": self.user["email"]})
        token = self.harness.db("users").find_one({"email": self.user["email"]})["password_reset_token"]
        response = self.client.post(f"/reset-password/{token}", data={
            "password": "short", "password_confirmation": "different"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.harness.db("users").find_one({"email": self.user["email"]})["password_hash"], "old-hash")

    def test_expired_link_rejected(self):
        from itsdangerous import URLSafeTimedSerializer
        serializer = URLSafeTimedSerializer("test-secret", salt="password-reset")
        token = serializer.dumps({"email": self.user["email"], "nonce": "test"})
        self.harness.db("users").update_one({"email": self.user["email"]}, {"$set": {
            "password_reset_token": token,
            "password_reset_expires": datetime.now(timezone.utc) - timedelta(minutes=1)}})
        self.assertEqual(self.client.get(f"/reset-password/{token}").status_code, 302)


if __name__ == "__main__":
    unittest.main()
