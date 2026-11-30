"""Ikamati: university residence life (rooms and swaps, maintenance, canteen, announcements, events, lost & found)."""
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import bcrypt, db, jwt


def create_app(config=Config):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)

    from .routes import BLUEPRINTS
    for bp, prefix in BLUEPRINTS:
        app.register_blueprint(bp, url_prefix=prefix)

    @jwt.unauthorized_loader
    @jwt.invalid_token_loader
    def _unauthorized(reason):
        return jsonify({"error": "Please sign in", "detail": reason}), 401

    @jwt.expired_token_loader
    def _expired(_h, _p):
        return jsonify({"error": "Your session expired, please sign in again"}), 401

    @app.errorhandler(HTTPException)
    def _http(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": e.description}), e.code
        return e

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/uploads/<path:name>")
    def uploads(name):
        return send_from_directory(app.config["UPLOAD_DIR"], name)

    dist = Path(app.config["FRONTEND_DIST"])

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            return jsonify({"error": "Not found"}), 404
        if not (dist / "index.html").exists():
            return "Frontend not built: run `npm install && npm run build` in frontend/ (or `npm run dev`).", 200
        if path and (dist / path).is_file():
            return send_from_directory(dist, path)
        return send_from_directory(dist, "index.html")

    with app.app_context():
        db.create_all()
        if app.config["SEED_DEMO_DATA"]:
            from .seed import seed_if_empty
            seed_if_empty()
    return app
