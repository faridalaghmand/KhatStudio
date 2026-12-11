"""WSGI entry point; no parent dispatcher or other applications are imported."""
from astan import create_app

application=create_app()
app=application
