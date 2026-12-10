"""Flask application entrypoint for RecipeBot AI."""

from typing import Optional

from flask import Flask, jsonify
from flask_cors import CORS

from ai_engine import validate_ai_startup
from config import Config
from routes.api import api_bp
from seed_data import seed_database


def create_app(db_path: Optional[str] = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["DATABASE_PATH"] = db_path or Config.DATABASE_PATH
    app.config["JSON_SORT_KEYS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024  # 1 MB request size limit
    # Preserve UTF-8 characters (Kannada, Hindi, Tamil, en-dash, emojis) in JSON responses
    app.json.ensure_ascii = False
    app.json.mimetype = "application/json; charset=utf-8"

    CORS(
        app,
        resources={r"/api/*": {"origins": Config.get_cors_origins()}},
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.after_request
    def ensure_utf8_and_security_headers(response):
        if response.mimetype == "application/json":
            response.headers["Content-Type"] = "application/json; charset=utf-8"
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    seed_database(app.config["DATABASE_PATH"])
    validate_ai_startup()
    app.register_blueprint(api_bp)

    @app.get("/")
    def root_index():
        return jsonify(
            {
                "service": "RecipeBot AI API",
                "status": "ok",
                "health_endpoint": "/api/health",
            }
        ), 200

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Endpoint not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_err):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(413)
    def payload_too_large(_err):
        return jsonify({"error": "Request payload too large (max 1 MB)"}), 413

    @app.errorhandler(500)
    def internal_error(_err):
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=Config.PORT,
        debug=Config.FLASK_ENV == "development",
    )
