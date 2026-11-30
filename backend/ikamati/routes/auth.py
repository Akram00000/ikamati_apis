"""Sign-in with the residence card ID, profiles and account management by the director.

Passwords are stored as bcrypt hashes. (The original stored them with reversible encryption and
returned every user's plain password to the director; generated passwords are now shown once.)
"""
from flask import Blueprint, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required

from ..extensions import bcrypt, db
from ..models import DIRECTOR, STAFF_ROLES, STUDENT, Residence, Room, User
from ..security import error, generate_password, login_required, payload, save_image

bp = Blueprint("auth", __name__)
profile_bp = Blueprint("profile", __name__)


def profile_of(user):
    residence = db.session.get(Residence, user.residence_id) if user.residence_id else None
    room = db.session.get(Room, user.room_id) if user.room_id else None
    return {
        "id": user.id, "first_name": user.first_name, "last_name": user.last_name, "role": user.role,
        "profilepic": user.profilepic, "phone": user.phone, "university": user.university,
        "must_change_password": user.must_change_password,
        "residence": residence.to_dict() if residence else None,
        "room": room.to_dict() if room else None,
    }


@bp.post("/login")
def login():
    data = payload()
    user_id, password = str(data.get("id") or "").strip(), data.get("password") or ""
    if not user_id or not password:
        return error("ID and password are required")
    user = db.session.get(User, user_id)
    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return error("Invalid ID or password", 401)
    if not user.active:
        return error("This account is disabled", 403)
    return jsonify({"access_token": create_access_token(identity=user.id),
                    "refresh_token": create_refresh_token(identity=user.id),
                    "role": user.role, "user": profile_of(user)})


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    return jsonify({"access_token": create_access_token(identity=get_jwt_identity())})


@bp.post("/change-password")
@login_required()
def change_password(user):
    data = payload()
    if not bcrypt.check_password_hash(user.password_hash, data.get("current_password") or ""):
        return error("Current password is incorrect", 400, details={"current_password": ["Incorrect"]})
    new = data.get("new_password") or ""
    if len(new) < 8 or not any(c.isdigit() for c in new):
        return error("Use at least 8 characters including a number", 400, details={"new_password": ["Too weak"]})
    user.password_hash = bcrypt.generate_password_hash(new).decode()
    user.must_change_password = False
    db.session.commit()
    return jsonify({"message": "Password changed"})


@bp.post("/add-worker")
@login_required(DIRECTOR)
def add_worker(director):
    """Create a staff or student account; the generated password is returned once."""
    data = payload()
    first, last = (data.get("first_name") or "").strip(), (data.get("last_name") or "").strip()
    role = data.get("role") or "maintenance"
    if not first or not last:
        return error("First name and last name are required")
    if role not in STAFF_ROLES + (STUDENT,):
        return error("Unknown role")
    user_id = (data.get("id") or "").strip()
    if not user_id:
        prefix = "S" if role != STUDENT else "2026"
        n = User.query.filter(User.id.like(f"{prefix}%")).count() + 1
        user_id = f"{prefix}{n:04d}"
        while db.session.get(User, user_id):
            n += 1
            user_id = f"{prefix}{n:04d}"
    elif db.session.get(User, user_id):
        return error("This ID is already used", 409)
    password = generate_password()
    room_id = data.get("room_id") or None
    if room_id and not db.session.get(Room, room_id):
        return error("Unknown room")
    user = User(id=user_id, first_name=first, last_name=last, role=role, residence_id=director.residence_id,
                room_id=room_id if role == STUDENT else None, must_change_password=True,
                password_hash=bcrypt.generate_password_hash(password).decode())
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "User created", "user": profile_of(user), "initial_password": password}), 201


@bp.get("/get-all-users")
@login_required(DIRECTOR)
def all_users(director):
    users = User.query.filter_by(residence_id=director.residence_id).order_by(User.role, User.last_name).all()
    rooms = {r.id: r for r in Room.query.filter_by(residence_id=director.residence_id).all()}
    return jsonify({"users": [dict(u.public(), active=u.active, room=rooms[u.room_id].label if u.room_id in rooms else None)
                              for u in users]})


@bp.post("/reset-password/<user_id>")
@login_required(DIRECTOR)
def reset_password(director, user_id):
    user = db.session.get(User, user_id)
    if not user or user.residence_id != director.residence_id:
        return error("User not found", 404)
    password = generate_password()
    user.password_hash = bcrypt.generate_password_hash(password).decode()
    user.must_change_password = True
    db.session.commit()
    return jsonify({"user_id": user.id, "new_password": password})


@bp.post("/set-active/<user_id>")
@login_required(DIRECTOR)
def set_active(director, user_id):
    user = db.session.get(User, user_id)
    if not user or user.residence_id != director.residence_id or user.id == director.id:
        return error("User not found", 404)
    user.active = bool(payload().get("active", True))
    db.session.commit()
    return jsonify({"user": dict(user.public(), active=user.active)})


@profile_bp.get("/getProfile")
@login_required()
def get_profile(user):
    return jsonify(profile_of(user))


@profile_bp.post("/editProfile")
@login_required()
def edit_profile(user):
    data = payload()
    if "phone" in data:
        user.phone = (data.get("phone") or "").strip() or None
    if "university" in data:
        user.university = (data.get("university") or "").strip() or None
    db.session.commit()
    return jsonify(profile_of(user))


@profile_bp.post("/editProfilePicture")
@login_required()
def edit_picture(user):
    try:
        url = save_image("file") or save_image("image")
    except ValueError as e:
        return error(str(e))
    if not url:
        return error("Choose an image")
    user.profilepic = url
    db.session.commit()
    return jsonify({"profilepic": url})
