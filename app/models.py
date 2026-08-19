"""
Relational data model (PostgreSQL via SQLAlchemy).

Four tables with real foreign keys and constraints -- a deliberately different
shape from a document store: ratings are one row per (video, user) enforced by a
unique constraint, and the aggregate rating is computed with SQL, not cached blobs.
"""
from datetime import datetime
from sqlalchemy import UniqueConstraint, ForeignKey, func
from .db import db


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    display_name = db.Column(db.String(80), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="consumer")  # consumer|creator
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    videos = db.relationship("Video", backref="creator", lazy=True)

    @property
    def is_creator(self):
        return self.role == "creator"


class Video(db.Model):
    __tablename__ = "videos"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    publisher = db.Column(db.String(120), default="")
    producer = db.Column(db.String(120), default="")
    genre = db.Column(db.String(40), default="Other", index=True)
    age_rating = db.Column(db.String(4), default="PG")
    blob_name = db.Column(db.String(200), nullable=False)
    video_url = db.Column(db.String(500), nullable=False)
    thumb_url = db.Column(db.String(500), default="")
    duration_sec = db.Column(db.Integer, default=0)
    tags = db.Column(db.Text, default="")          # auto tags from Azure AI Vision
    status = db.Column(db.String(20), default="ready")
    views = db.Column(db.Integer, default=0)
    created_by = db.Column(db.Integer, ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    comments = db.relationship("Comment", backref="video", lazy=True,
                               cascade="all, delete-orphan")
    ratings = db.relationship("Rating", backref="video", lazy=True,
                              cascade="all, delete-orphan")

    def avg_rating(self):
        r = db.session.query(func.coalesce(func.avg(Rating.stars), 0)) \
            .filter(Rating.video_id == self.id).scalar()
        return round(float(r), 1)

    def rating_count(self):
        return db.session.query(func.count(Rating.id)) \
            .filter(Rating.video_id == self.id).scalar()


class Comment(db.Model):
    __tablename__ = "comments"
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, ForeignKey("videos.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, ForeignKey("users.id"), nullable=False)
    author_name = db.Column(db.String(80), nullable=False)
    body = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Rating(db.Model):
    __tablename__ = "ratings"
    __table_args__ = (UniqueConstraint("video_id", "user_id", name="uq_rating_once"),)
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, ForeignKey("videos.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, ForeignKey("users.id"), nullable=False)
    stars = db.Column(db.Integer, nullable=False)   # 1..5
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
