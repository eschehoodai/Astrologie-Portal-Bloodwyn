"""Vercel Serverless Function Entrypoint für die FastAPI-Anwendung."""

from backend.app import app

__all__ = ["app"]
