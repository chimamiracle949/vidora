"""
Grant the creator role to a user (there is no public creator sign-up).

    python -m seed.promote someone@example.com
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.db import db
from app.models import User

if len(sys.argv) < 2:
    print("usage: python -m seed.promote <email>")
    raise SystemExit(1)

email = sys.argv[1].strip().lower()
app = create_app()
with app.app_context():
    user = User.query.filter_by(email=email).first()
    if not user:
        print("No user with email", email)
        raise SystemExit(1)
    user.role = "creator"
    db.session.commit()
    print(f"{email} is now a creator.")
