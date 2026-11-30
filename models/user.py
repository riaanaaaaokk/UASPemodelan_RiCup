from bson import ObjectId
from flask_login import UserMixin

from db import col


class User(UserMixin):
    def __init__(self, doc):
        self.id = str(doc["_id"])
        self.nama = doc["nama"]
        self.email = doc["email"]
        self.password_hash = doc["password_hash"]
        self.role = doc["role"]
        self.nim_nip = doc.get("nim_nip", "")
        self.no_telp = doc.get("no_telp", "")
        self.institusi = doc.get("institusi", "")

    @property
    def is_admin(self):
        return self.role == "admin"


def get_user_by_id(user_id):
    doc = col("users").find_one({"_id": ObjectId(user_id)})
    return User(doc) if doc else None


def get_user_by_email(email):
    doc = col("users").find_one({"email": email})
    return User(doc) if doc else None


def create_participant(nama, email, password_hash, nim_nip, no_telp, institusi):
    result = col("users").insert_one(
        {
            "nama": nama,
            "email": email,
            "password_hash": password_hash,
            "role": "peserta",
            "nim_nip": nim_nip,
            "no_telp": no_telp,
            "institusi": institusi,
        }
    )
    return str(result.inserted_id)
