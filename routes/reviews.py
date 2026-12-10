"""Ulasan kegiatan oleh peserta dengan pendaftaran diterima."""
from datetime import datetime

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, request, session, url_for
from flask_login import current_user, login_required

from db import col
from i18n import get_lang, translate
from routes.master import required_record
from timeutil import now

bp = Blueprint("reviews", __name__)


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


@bp.post("/events/<event_id>/reviews")
@login_required
def submit(event_id):
    if current_user.role != "peserta":
        abort(403)
    event = required_record("events", event_id)
    if not col("registrations").find_one({"event_id": event["_id"], "user_id": ObjectId(current_user.id),
                                           "status": "diterima"}):
        abort(403)
    tujuan = redirect(url_for("master.event_detail", event_id=event_id))
    try:
        rating = int(request.form.get("rating", ""))
    except ValueError:
        flash(_t("msg_rating_invalid"), "error")
        return tujuan
    comment = request.form.get("komentar", "").strip()
    if not 1 <= rating <= 5:
        flash(_t("msg_rating_invalid"), "error")
        return tujuan
    if len(comment) > 1000:
        flash(_t("msg_comment_too_long"), "error")
        return tujuan
    col("reviews").update_one({"event_id": event["_id"], "user_id": ObjectId(current_user.id)},
                               {"$set": {"rating": rating, "komentar": comment, "tanggal": now()}},
                               upsert=True)
    flash(_t("msg_review_saved"), "success")
    return redirect(url_for("master.event_detail", event_id=event_id))
