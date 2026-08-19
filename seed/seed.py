"""
Seed a demo creator, a demo viewer, and a few sample clips so the dashboard is
not empty for the walkthrough. Run inside the container or with the same env:

    python -m seed.seed
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.db import db
from app.models import User, Video
from app.auth import hash_password

SAMPLES = [
    ("Big Buck Bunny", "Animation", "PG", "Blender Foundation",
     "https://storage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
     "https://storage.googleapis.com/gtv-videos-bucket/sample/images/BigBuckBunny.jpg",
     "animation,rabbit,outdoor"),
    ("Elephants Dream", "Animation", "PG", "Orange Open Movie",
     "https://storage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
     "https://storage.googleapis.com/gtv-videos-bucket/sample/images/ElephantsDream.jpg",
     "animation,machine,fantasy"),
    ("For Bigger Blazes", "Technology", "U", "Google",
     "https://storage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4",
     "https://storage.googleapis.com/gtv-videos-bucket/sample/images/ForBiggerBlazes.jpg",
     "device,screen,indoor"),
]

app = create_app()
with app.app_context():
    db.create_all()

    creator = User.query.filter_by(email="creator@vidora.dev").first()
    if not creator:
        creator = User(email="creator@vidora.dev", display_name="Demo Creator",
                       password_hash=hash_password("creator123"), role="creator")
        db.session.add(creator)

    if not User.query.filter_by(email="viewer@vidora.dev").first():
        db.session.add(User(email="viewer@vidora.dev", display_name="Demo Viewer",
                            password_hash=hash_password("viewer123"), role="consumer"))
    db.session.commit()

    if Video.query.count() == 0:
        for title, genre, age, pub, url, thumb, tags in SAMPLES:
            db.session.add(Video(
                title=title, genre=genre, age_rating=age, publisher=pub,
                description="Sample clip for the Vidora demo.",
                video_url=url, thumb_url=thumb, blob_name=title.lower().replace(" ", "_"),
                tags=tags, status="ready", created_by=creator.id, duration_sec=60,
            ))
        db.session.commit()

    print("Seeded users (creator@vidora.dev / creator123, viewer@vidora.dev / viewer123) and",
          Video.query.count(), "videos.")
