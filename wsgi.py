"""WSGI entry point for Gunicorn."""
from server.app import create_app

app = create_app()
