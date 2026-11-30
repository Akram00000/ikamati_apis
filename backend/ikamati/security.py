import secrets
import string
import uuid
from functools import wraps
from pathlib import Path

from flask import current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from .extensions import db
from .models import User

ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp", "gif"}


def error(message, status=400, **extra):
    return jsonify({"error": message, **extra}), status


def login_required(*roles):
    """Inject the signed-in user; optionally restrict to roles."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = db.session.get(User, get_jwt_identity())
            if not user or not user.active:
                return error("Account not found or disabled", 401)
            if roles and user.role not in roles:
                return error("You do not have permission to do this", 403)
            return fn(user, *args, **kwargs)
        return wrapper
    return decorator


def generate_password(length=12):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def save_image(field="image"):
    """Store an uploaded image under UPLOAD_DIR and return its public URL, or None."""
    file = request.files.get(field)
    if not file or not file.filename:
        return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_IMAGES:
        raise ValueError("Only PNG, JPG, WEBP or GIF images are accepted")
    folder = Path(current_app.config["UPLOAD_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(folder / name)
    return f"/uploads/{name}"


def payload():
    """JSON body or multipart form fields, whichever the client sent."""
    if request.is_json:
        return request.get_json() or {}
    return request.form.to_dict()
