"""Shim kompatibilitas: modul inti ada di `core/i18n.py`. Lihat `db.py`."""
from core import i18n as _core

globals().update({name: value for name, value in vars(_core).items()
                  if not name.startswith("__")})
