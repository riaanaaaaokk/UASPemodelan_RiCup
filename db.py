"""Shim kompatibilitas: modul inti ada di `core/db.py`.

Dipertahankan agar impor `from db import col` di seluruh proyek tetap berjalan
tanpa diubah. Karena shim ini mengekspos ulang atribut modulnya lewat
`globals().update()`, hasil monkeypatch seperti `db._client = ...` atau
`patch.object(db, "col", ...)` tetap berlaku di `core.db`.
"""
from core import db as _core

globals().update({name: value for name, value in vars(_core).items()
                  if not name.startswith("__")})
