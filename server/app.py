"""Flask app factory for Zula Open House event application."""
import uuid
import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from server.db import get_db, close_db, init_db
from server.seed import seed_db


def create_app(test_config=None):
    """Create and configure Flask app."""
    app = Flask(__name__)

    # Load config
    default_db = '/data/openhouse.db' if os.getenv('FLASK_ENV') == 'production' else 'openhouse.db'
    app.config['DATABASE_PATH'] = os.getenv('DATABASE_PATH', default_db)

    # Override with test config if provided
    if test_config:
        app.config.update(test_config)

    # Enable CORS
    CORS(app, origins="*")

    # Initialize database on first request
    with app.app_context():
        db = get_db()
        # Create tables if not exist
        init_db()
        # Seed data (only in production, not in tests)
        if not app.config.get('TESTING'):
            seed_db(db)

    # Register teardown function
    app.teardown_appcontext(close_db)

    # Standard error response helper
    def error_response(code, message, status_code):
        return jsonify({
            "error": {
                "code": code,
                "message": message,
                "request_id": str(uuid.uuid4())
            }
        }), status_code

    # Error handlers
    @app.errorhandler(400)
    def bad_request(e):
        return error_response("BAD_REQUEST", str(e.description or "Bad request"), 400)

    @app.errorhandler(404)
    def not_found(e):
        return error_response("NOT_FOUND", "Resource not found", 404)

    @app.errorhandler(409)
    def conflict(e):
        return error_response("CONFLICT", str(e.description or "Conflict"), 409)

    @app.errorhandler(422)
    def unprocessable_entity(e):
        return error_response("UNPROCESSABLE_ENTITY", str(e.description or "Validation failed"), 422)

    @app.errorhandler(500)
    def internal_error(e):
        return error_response("INTERNAL_ERROR", "Internal server error", 500)

    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return jsonify({"status": "ok"})

    # Register route blueprints
    from server.routes.registration import registration_bp
    from server.routes.admin_stations import stations_bp
    from server.routes.admin_interests import interests_bp
    from server.routes.admin_guests import guests_bp
    from server.routes.admin_queue import queue_bp
    from server.routes.admin_export import export_bp

    app.register_blueprint(registration_bp)
    app.register_blueprint(stations_bp)
    app.register_blueprint(interests_bp)
    app.register_blueprint(guests_bp)
    app.register_blueprint(queue_bp)
    app.register_blueprint(export_bp)

    # SPA fallback — serve React frontend in production
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    if os.path.exists(os.path.join(static_dir, 'index.html')):
        @app.route('/', defaults={'path': ''})
        @app.route('/<path:path>')
        def serve_spa(path):
            # Serve static files if they exist (JS, CSS, images)
            file_path = os.path.join(static_dir, path)
            if path and os.path.exists(file_path) and os.path.isfile(file_path):
                return send_from_directory(static_dir, path)
            # Otherwise serve index.html for client-side routing
            return send_from_directory(static_dir, 'index.html')

    return app

