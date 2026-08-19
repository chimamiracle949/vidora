"""
Vidora -- application factory.

A containerised Flask monolith (server-rendered, multi-page) that runs as one
Docker image on Azure Container Apps. This is the opposite architecture to a
serverless/SPA design: one horizontally-scaled container process serves both the
HTML pages and the JSON used by the small amount of in-page AJAX.
"""
from flask import Flask, session, g
from .config import Config
from .db import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    # blueprints
    from .routes.main import bp as main_bp
    from .routes.auth_routes import bp as auth_bp
    from .routes.creator import bp as creator_bp
    from .routes.api import bp as api_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(creator_bp)
    app.register_blueprint(api_bp)

    # make the signed-in user + config lists available to every template
    from .models import User

    @app.before_request
    def _load_user():
        g.user = None
        uid = session.get("uid")
        if uid:
            g.user = db.session.get(User, uid)

    @app.context_processor
    def _inject():
        return {"current_user": getattr(g, "user", None),
                "GENRES": app.config["GENRES"]}

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}, 200

    with app.app_context():
        db.create_all()

    return app
