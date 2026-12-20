"""Jalankan RiCup tanpa MongoDB Atlas memakai MongoDB tiruan di memori (data hilang saat berhenti).

Jalankan dari akar proyek: .venv/Scripts/python.exe scripts/run_local.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mongomock
import mongomock.gridfs
import pymongo

mongomock.gridfs.enable_gridfs_integration()
pymongo.MongoClient = mongomock.MongoClient

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from core import db as core_db
core_db._client = mongomock.MongoClient()
core_db.database = core_db._client[os.environ.get("MONGO_DB", "seminar_conference")]

import init_db
import seed_many
init_db.main()
seed_many.main()

from app import create_app
app = create_app()
app.run(host="127.0.0.1", port=5000, debug=False)
