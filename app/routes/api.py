"""
Small JSON endpoints used by the watch page's in-line AJAX (post a comment,
set a rating). Everything else in Vidora is a full server-rendered page; this is
the only JSON surface, and it is intentionally minimal.
"""
from flask import Blueprint, request, jsonify, abort
from ..db import db
from ..models import Video, Comment, Rating
from ..auth import current_user
from .. import cache

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.post("/video/<int:vid>/comments")
def add_comment(vid):
    user = current_user()
    if not user:
        return jsonify(error="Sign in to comment."), 401
    video = db.session.get(Video, vid)
    if not video:
        abort(404)
    body = (request.json or {}).get("body", "").strip()
    if not body:
        return jsonify(error="Comment cannot be empty."), 400
    if len(body) > 1000:
        return jsonify(error="Comment is too long."), 400
    c = Comment(video_id=vid, user_id=user.id,
                author_name=user.display_name, body=body)
    db.session.add(c)
    db.session.commit()
    return jsonify(author=c.author_name, body=c.body,
                   when=c.created_at.strftime("%d %b %Y %H:%M")), 201


@bp.post("/video/<int:vid>/rating")
def set_rating(vid):
    user = current_user()
    if not user:
        return jsonify(error="Sign in to rate."), 401
    video = db.session.get(Video, vid)
    if not video:
        abort(404)
    try:
        stars = int((request.json or {}).get("stars"))
    except (TypeError, ValueError):
        return jsonify(error="Invalid rating."), 400
    if not 1 <= stars <= 5:
        return jsonify(error="Rating must be 1 to 5."), 400

    existing = Rating.query.filter_by(video_id=vid, user_id=user.id).first()
    if existing:
        existing.stars = stars
    else:
        db.session.add(Rating(video_id=vid, user_id=user.id, stars=stars))
    db.session.commit()
    cache.clear("home")
    return jsonify(avg=video.avg_rating(), count=video.rating_count())
