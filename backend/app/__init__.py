import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from .extensions import db
from .config import Config


def create_app(config: Config | None = None) -> Flask:
    app = Flask(__name__)
    cfg = config or Config.from_env()
    app.config.update(
        SQLALCHEMY_DATABASE_URI=cfg.database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY=cfg.jwt_secret,
        JWT_ACCESS_TOKEN_EXPIRES=False,
        MAX_CONTENT_LENGTH=32 * 1024 * 1024,
        APP_CONFIG=cfg,
    )

    db.init_app(app)
    JWTManager(app)
    CORS(
        app,
        resources={r"/api/*": {"origins": cfg.cors_origins}},
        supports_credentials=True,
    )

    from .routes.auth import bp as auth_bp
    from .routes.jobs import bp as jobs_bp
    from .routes.photos import bp as photos_bp
    from .routes.layouts import bp as layouts_bp
    from .routes.catalog import bp as catalog_bp
    from .routes.proofs import bp as proofs_bp
    from .routes.exports import bp as exports_bp
    from .routes.operator import bp as operator_bp
    from .routes.demo import bp as demo_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(jobs_bp, url_prefix="/api/jobs")
    app.register_blueprint(photos_bp, url_prefix="/api/jobs")
    app.register_blueprint(layouts_bp, url_prefix="/api/jobs")
    app.register_blueprint(proofs_bp, url_prefix="/api/jobs")
    app.register_blueprint(exports_bp, url_prefix="/api/jobs")
    app.register_blueprint(catalog_bp, url_prefix="/api/catalog")
    app.register_blueprint(operator_bp, url_prefix="/api/operator")
    app.register_blueprint(demo_bp, url_prefix="/api/demo")

    @app.get("/api/health")
    def health():
        return jsonify({"ok": True})

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": str(e.description) if hasattr(e, "description") else "bad request"}), 400

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "forbidden"}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "not found"}), 404

    return app
