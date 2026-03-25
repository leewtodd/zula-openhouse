"""PIN authentication middleware for admin endpoints."""
import functools
import os
import uuid
from flask import request, jsonify


def require_admin_pin(f):
    """Decorator to verify X-Admin-Pin header against ADMIN_PIN env var."""
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        pin = request.headers.get('X-Admin-Pin')
        expected = os.environ.get('ADMIN_PIN', '1234')
        if not pin or pin != expected:
            return jsonify({
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Invalid or missing admin PIN.",
                    "request_id": str(uuid.uuid4())
                }
            }), 401
        return f(*args, **kwargs)
    return decorated

