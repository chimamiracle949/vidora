"""
Own identity + access control (deliberately not an external identity provider).

Passwords are hashed with bcrypt (passlib). The signed-in user id lives in a
server-side Flask session cookie. Two decorators guard the routes: one for any
signed-in user, one that additionally requires the creator role.
"""
from functools import wraps
from flask import session, redirect, url_for, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from .db import db
from .models import User


def hash_password(raw):
    # Werkzeug's PBKDF2-SHA256 -- ships with Flask, no external crypto dependency
    return generate_password_hash(raw)


def verify_password(raw, hashed):
    try:
        return check_password_hash(hashed, raw)
    except Exception:
        return False


def login_user(user):
    session["uid"] = user.id


def logout_user():
    session.pop("uid", None)


def current_user():
    return getattr(g, "user", None)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please sign in to continue.", "warn")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def creator_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        u = current_user()
        if not u:
            flash("Please sign in to continue.", "warn")
            return redirect(url_for("auth.login"))
        if not u.is_creator:
            flash("Your account is a viewer. Only creators can upload.", "warn")
            return redirect(url_for("main.index"))
        return view(*args, **kwargs)
    return wrapped
