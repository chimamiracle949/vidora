"""
Public pages: the latest-videos dashboard, PostgreSQL full-text search, and the
watch page. The unfiltered dashboard is served from Redis when warm.
"""
from flask import Blueprint, render_template, request, abort
from sqlalchemy import func
from ..db import db
from ..models import Video
from .. import cache

bp = Blueprint("main", __name__)


def _card(v):
    return {
        "id": v.id, "title": v.title, "genre": v.genre, "age_rating": v.age_rating,
        "thumb_url": v.thumb_url, "publisher": v.publisher, "views": v.views,
        "duration": v.duration_sec, "creator": v.creator.display_name if v.creator else "",
        "avg": v.avg_rating(), "count": v.rating_count(),
    }


def _search_query(search, genre):
    q = Video.query.filter(Video.status == "ready")
    if search:
        haystack = func.to_tsvector(
            "english",
            func.concat_ws(" ", Video.title, Video.description, Video.tags,
                           Video.publisher, Video.producer, Video.genre),
        )
        q = q.filter(haystack.op("@@")(func.plainto_tsquery("english", search)))
    if genre:
        q = q.filter(Video.genre == genre)
    return q.order_by(Video.created_at.desc())


@bp.get("/")
def index():
    search = (request.args.get("q") or "").strip()
    genre = (request.args.get("genre") or "").strip()

    # hot path (no filters) is cached in Redis for a few seconds
    if not search and not genre:
        cards = cache.get_json("home:latest")
        if cards is None:
            cards = [_card(v) for v in _search_query("", "").limit(60).all()]
            cache.set_json("home:latest", cards)
    else:
        cards = [_card(v) for v in _search_query(search, genre).limit(60).all()]

    return render_template("index.html", cards=cards, search=search,
                           genre=genre)


@bp.get("/video/<int:vid>")
def watch(vid):
    video = db.session.get(Video, vid)
    if not video or video.status != "ready":
        abort(404)
    video.views = (video.views or 0) + 1
    db.session.commit()
    comments = sorted(video.comments, key=lambda c: c.created_at, reverse=True)
    tags = [t for t in (video.tags or "").split(",") if t]
    return render_template("watch.html", v=video, comments=comments,
                           avg=video.avg_rating(), count=video.rating_count(),
                           tags=tags)
