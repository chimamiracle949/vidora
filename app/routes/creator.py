"""
Creator upload flow (server-side, through the container):

  browser POST (multipart)  ->  temp file
     -> ffmpeg: duration + thumbnail        (media conversion)
     -> Azure AI Vision: tag the thumbnail  (media analysis)
     -> upload video + thumbnail to Blob
     -> insert Video row (Postgres)         + invalidate the dashboard cache
"""
import os, uuid, tempfile
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, current_app)
from ..db import db
from ..models import Video
from ..auth import creator_required, current_user
from .. import media, vision, storage, cache

bp = Blueprint("creator", __name__)


@bp.get("/upload")
@creator_required
def upload_form():
    return render_template("upload.html")


@bp.post("/upload")
@creator_required
def upload():
    f = request.files.get("video")
    title = (request.form.get("title") or "").strip()
    if not title:
        flash("Title is required.", "warn")
        return render_template("upload.html")
    if not f or not f.filename:
        flash("Please choose a video file.", "warn")
        return render_template("upload.html")
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if ext not in current_app.config["ALLOWED_EXT"]:
        flash("Unsupported file type. Use mp4, webm, mov or m4v.", "warn")
        return render_template("upload.html")

    # 1. save upload to a temp file so ffmpeg can read it
    fd, tmp = tempfile.mkstemp(suffix="." + ext)
    os.close(fd)
    f.save(tmp)
    try:
        # 2. media conversion: duration + poster thumbnail
        duration, thumb = media.process(tmp)
        # 3. cognitive tags from the thumbnail
        tags = vision.tag_image(thumb) if thumb else []
        # 4. push both objects to Blob
        key = uuid.uuid4().hex
        video_url = storage.upload_blob(f"{key}.{ext}", open(tmp, "rb").read(),
                                        f.mimetype or "video/mp4")
        thumb_url = ""
        if thumb:
            thumb_url = storage.upload_blob(f"{key}.jpg", thumb, "image/jpeg")
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass

    # 5. persist metadata in Postgres
    genres = current_app.config["GENRES"]
    ages = current_app.config["AGE_RATINGS"]
    v = Video(
        title=title,
        description=(request.form.get("description") or "").strip(),
        publisher=(request.form.get("publisher") or "").strip(),
        producer=(request.form.get("producer") or "").strip(),
        genre=request.form.get("genre") if request.form.get("genre") in genres else "Other",
        age_rating=request.form.get("age_rating") if request.form.get("age_rating") in ages else "PG",
        blob_name=f"{key}.{ext}", video_url=video_url, thumb_url=thumb_url,
        duration_sec=duration, tags=",".join(tags), status="ready",
        created_by=current_user().id,
    )
    db.session.add(v)
    db.session.commit()
    cache.clear("home")
    flash("Published! Thumbnail and tags were generated automatically.", "ok")
    return redirect(url_for("main.watch", vid=v.id))
