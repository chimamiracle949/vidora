"""
Sign up / sign in / sign out. Viewers self-register; the creator role is granted
by an administrator (see seed/promote.py) -- there is no public creator sign-up,
which matches the brief.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..db import db
from ..models import User
from ..auth import hash_password, verify_password, login_user, logout_user

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        name = (request.form.get("name") or "").strip()
        pw = request.form.get("password") or ""
        if not email or not name or len(pw) < 6:
            flash("Name, email and a password of 6+ characters are required.", "warn")
            return render_template("register.html", email=email, name=name)
        if User.query.filter_by(email=email).first():
            flash("That email is already registered.", "warn")
            return render_template("register.html", email=email, name=name)
        user = User(email=email, display_name=name,
                    password_hash=hash_password(pw), role="consumer")
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Welcome to Vidora!", "ok")
        return redirect(url_for("main.index"))
    return render_template("register.html", email="", name="")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        pw = request.form.get("password") or ""
        user = User.query.filter_by(email=email).first()
        if not user or not verify_password(pw, user.password_hash):
            flash("Incorrect email or password.", "warn")
            return render_template("login.html", email=email)
        login_user(user)
        return redirect(url_for("main.index"))
    return render_template("login.html", email="")


@bp.get("/logout")
def logout():
    logout_user()
    flash("Signed out.", "ok")
    return redirect(url_for("main.index"))
