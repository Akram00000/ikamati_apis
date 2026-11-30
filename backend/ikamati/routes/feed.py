"""Announcements, events and lost & found: everything is scoped to the user's residence."""
from datetime import datetime

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import ADMINISTRATION, DIRECTOR, Announcement, Event, EventAttendee, LostItem, User, utcnow
from ..security import error, login_required, payload, save_image

announcements_bp = Blueprint("announcements", __name__)
events_bp = Blueprint("events", __name__)
lost_bp = Blueprint("lost_items", __name__)
PUBLISHERS = (ADMINISTRATION, DIRECTOR)
EVENT_CATEGORIES = ("cultural", "sport", "academic", "social", "religious")


def _page():
    offset = max(0, request.args.get("offset", 0, type=int))
    limit = min(50, max(1, request.args.get("limit", 10, type=int)))
    return offset, limit


def _authors(rows):
    ids = {r.user_id for r in rows}
    return {u.id: u for u in User.query.filter(User.id.in_(ids)).all()} if ids else {}


def _image_or_error():
    try:
        return save_image("image"), None
    except ValueError as e:
        return None, error(str(e))


# ---- announcements --------------------------------------------------------------------------------------------

@announcements_bp.get("/getAll")
@login_required()
def list_announcements(user):
    offset, limit = _page()
    q = Announcement.query.filter_by(residence_id=user.residence_id, deleted=False)
    total = q.count()
    rows = q.order_by(Announcement.pinned.desc(), Announcement.created_at.desc()).offset(offset).limit(limit).all()
    authors = _authors(rows)
    return jsonify({"data": [a.to_dict(authors.get(a.user_id)) for a in rows], "total": total,
                    "can_publish": user.role in PUBLISHERS})


@announcements_bp.post("/add")
@login_required(*PUBLISHERS)
def add_announcement(user):
    text = (payload().get("text") or "").strip()
    image, err = _image_or_error()
    if err:
        return err
    if not text and not image:
        return error("Write a message or attach an image")
    a = Announcement(user_id=user.id, residence_id=user.residence_id, text=text, image=image,
                     pinned=str(payload().get("pinned", "")).lower() in ("1", "true"))
    db.session.add(a)
    db.session.commit()
    return jsonify({"data": a.to_dict(user)}), 201


@announcements_bp.post("/edit")
@login_required(*PUBLISHERS)
def edit_announcement(user):
    data = payload()
    a = db.session.get(Announcement, data.get("id"))
    if not a or a.deleted or a.residence_id != user.residence_id:
        return error("Announcement not found", 404)
    if a.user_id != user.id and user.role != DIRECTOR:
        return error("You can only edit your own announcements", 403)
    if "text" in data:
        a.text = (data.get("text") or "").strip()
    if "pinned" in data:
        a.pinned = str(data.get("pinned")).lower() in ("1", "true")
    image, err = _image_or_error()
    if err:
        return err
    if image:
        a.image = image
    db.session.commit()
    return jsonify({"data": a.to_dict(db.session.get(User, a.user_id))})


@announcements_bp.delete("/delete")
@login_required(*PUBLISHERS)
def delete_announcement(user):
    a = db.session.get(Announcement, payload().get("id") or request.args.get("id"))
    if not a or a.deleted or a.residence_id != user.residence_id:
        return error("Announcement not found", 404)
    if a.user_id != user.id and user.role != DIRECTOR:
        return error("You can only delete your own announcements", 403)
    a.deleted = True
    db.session.commit()
    return jsonify({"message": "Announcement deleted"})


# ---- events ---------------------------------------------------------------------------------------------------

def _event_dict(e, user, authors=None):
    going = EventAttendee.query.filter_by(event_id=e.id).count()
    me = EventAttendee.query.filter_by(event_id=e.id, user_id=user.id).first() is not None
    author = (authors or {}).get(e.user_id) or db.session.get(User, e.user_id)
    return e.to_dict(author, going, me)


@events_bp.get("/getAll")
@login_required()
def list_events(user):
    offset, limit = _page()
    q = Event.query.filter_by(residence_id=user.residence_id, deleted=False)
    if (category := request.args.get("category")):
        q = q.filter_by(category=category)
    when = request.args.get("when", "upcoming")
    now = utcnow()
    q = q.filter(Event.starts_at >= now) if when == "upcoming" else q.filter(Event.starts_at < now) if when == "past" else q
    order = Event.starts_at.asc() if when == "upcoming" else Event.starts_at.desc()
    total = q.count()
    rows = q.order_by(order).offset(offset).limit(limit).all()
    authors = _authors(rows)
    return jsonify({"data": [_event_dict(e, user, authors) for e in rows], "total": total,
                    "categories": list(EVENT_CATEGORIES), "can_publish": user.role in PUBLISHERS})


def _parse_event(data, partial=False):
    out = {}
    for key in ("name", "description", "category", "location"):
        if key in data:
            out[key] = (data.get(key) or "").strip()
    if "starts_at" in data:
        try:
            out["starts_at"] = datetime.fromisoformat(str(data["starts_at"]).replace("Z", ""))
        except ValueError:
            raise ValueError("Invalid date and time")
    if not partial:
        if not out.get("name") or not out.get("category") or "starts_at" not in out:
            raise ValueError("Name, category and date are required")
    if "category" in out and out["category"] not in EVENT_CATEGORIES:
        raise ValueError(f"Category must be one of: {', '.join(EVENT_CATEGORIES)}")
    return out


@events_bp.post("/add")
@login_required(*PUBLISHERS)
def add_event(user):
    try:
        fields = _parse_event(payload())
        image = save_image("image")
    except ValueError as e:
        return error(str(e))
    e = Event(user_id=user.id, residence_id=user.residence_id, image=image, **fields)
    db.session.add(e)
    db.session.commit()
    return jsonify({"data": _event_dict(e, user)}), 201


@events_bp.post("/edit")
@login_required(*PUBLISHERS)
def edit_event(user):
    data = payload()
    e = db.session.get(Event, data.get("id"))
    if not e or e.deleted or e.residence_id != user.residence_id:
        return error("Event not found", 404)
    if e.user_id != user.id and user.role != DIRECTOR:
        return error("You can only edit your own events", 403)
    try:
        fields = _parse_event(data, partial=True)
        image = save_image("image")
    except ValueError as err:
        return error(str(err))
    for k, v in fields.items():
        setattr(e, k, v)
    if image:
        e.image = image
    db.session.commit()
    return jsonify({"data": _event_dict(e, user)})


@events_bp.delete("/delete")
@login_required(*PUBLISHERS)
def delete_event(user):
    e = db.session.get(Event, payload().get("id") or request.args.get("id"))
    if not e or e.deleted or e.residence_id != user.residence_id:
        return error("Event not found", 404)
    if e.user_id != user.id and user.role != DIRECTOR:
        return error("You can only delete your own events", 403)
    e.deleted = True
    db.session.commit()
    return jsonify({"message": "Event deleted"})


@events_bp.post("/<event_id>/attend")
@login_required()
def toggle_attend(user, event_id):
    e = db.session.get(Event, event_id)
    if not e or e.deleted or e.residence_id != user.residence_id:
        return error("Event not found", 404)
    row = db.session.get(EventAttendee, (event_id, user.id))
    if row:
        db.session.delete(row)
    else:
        db.session.add(EventAttendee(event_id=event_id, user_id=user.id))
    db.session.commit()
    return jsonify({"data": _event_dict(e, user)})


# ---- lost & found ---------------------------------------------------------------------------------------------

@lost_bp.get("/getAll")
@login_required()
def list_lost(user):
    offset, limit = _page()
    q = LostItem.query.filter_by(residence_id=user.residence_id, deleted=False)
    if (kind := request.args.get("kind")) in ("lost", "found"):
        q = q.filter_by(kind=kind)
    if request.args.get("resolved") != "1":
        q = q.filter_by(resolved=False)
    total = q.count()
    rows = q.order_by(LostItem.created_at.desc()).offset(offset).limit(limit).all()
    authors = _authors(rows)
    return jsonify({"data": [i.to_dict(authors.get(i.user_id)) for i in rows], "total": total})


@lost_bp.post("/add")
@login_required()
def add_lost(user):
    data = payload()
    text = (data.get("text") or "").strip()
    if len(text) < 3:
        return error("Describe the item")
    image, err = _image_or_error()
    if err:
        return err
    item = LostItem(user_id=user.id, residence_id=user.residence_id, text=text, image=image,
                    kind=data.get("kind") if data.get("kind") in ("lost", "found") else "lost",
                    location=(data.get("location") or "").strip() or None)
    db.session.add(item)
    db.session.commit()
    return jsonify({"data": item.to_dict(user)}), 201


@lost_bp.post("/edit")
@login_required()
def edit_lost(user):
    data = payload()
    item = db.session.get(LostItem, str(data.get("id")))
    if not item or item.deleted:
        return error("Item not found", 404)
    if item.user_id != user.id:
        return error("You can only edit your own posts", 403)
    if "text" in data:
        item.text = (data.get("text") or "").strip()
    if "location" in data:
        item.location = (data.get("location") or "").strip() or None
    if "resolved" in data:
        item.resolved = str(data.get("resolved")).lower() in ("1", "true")
    image, err = _image_or_error()
    if err:
        return err
    if image:
        item.image = image
    db.session.commit()
    return jsonify({"data": item.to_dict(user)})


@lost_bp.delete("/delete")
@login_required()
def delete_lost(user):
    item = db.session.get(LostItem, str(payload().get("id") or request.args.get("id")))
    if not item or item.deleted:
        return error("Item not found", 404)
    if item.user_id != user.id and user.role not in PUBLISHERS:
        return error("You can only delete your own posts", 403)
    item.deleted = True
    db.session.commit()
    return jsonify({"message": "Post deleted"})
