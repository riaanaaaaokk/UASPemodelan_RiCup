"""Shim kompatibilitas: modul inti ada di `core/middleware.py`. Lihat `db.py`."""
from core import middleware as _core

globals().update({name: value for name, value in vars(_core).items()
                  if not name.startswith("__")})
