"""Canteen menu, maintenance tickets, rooms and room swaps, and the director's overview."""
from collections import Counter
from datetime import timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from ..extensions import db
from ..models import (ADMINISTRATION, CANTEEN, DAYS, DIRECTOR, MAINTENANCE, STUDENT, CanteenMenu, Event, LostItem,
                      MaintenanceRequest, Room, RoomSwapRequest, User, utcnow)
from ..security import error, login_required, payload

canteen_bp = Blueprint("canteen", __name__)
maintenance_bp = Blueprint("maintenance", __name__)
rooms_bp = Blueprint("rooms", __name__)
swap_bp = Blueprint("room_swap", __name__)
dashboard_bp = Blueprint("dashboard", __name__)
MAINTENANCE_CATEGORIES = ("plumbing", "electricity", "heating", "furniture", "internet", "cleaning", "other")


# ---- canteen --------------------------------------------------------------------------------------------------

@canteen_bp.get("/getMenu")
@login_required()
def get_menu(user):
    rows = {m.day: m for m in CanteenMenu.query.filter_by(residence_id=user.residence_id).all()}
    day = (request.args.get("day") or "").lower()
    if day:
        if day not in DAYS:
            return error("Unknown day")
        return jsonify({"data": rows[day].to_dict() if day in rows else None})
    return jsonify({"data": [rows[d].to_dict() if d in rows else {"day": d} for d in DAYS],
                    "can_edit": user.role in (CANTEEN, DIRECTOR)})


@canteen_bp.post("/editMenu")
@login_required(CANTEEN, DIRECTOR)
def edit_menu(user):
    """Create or update one day's menu (also reachable as /addMenu, the original name)."""
    data = payload()
    day = (data.get("day") or "").lower()
    if day not in DAYS:
        return error("Choose a day of the week")
    menu = CanteenMenu.query.filter_by(residence_id=user.residence_id, day=day).first()
    if not menu:
        menu = CanteenMenu(residence_id=user.residence_id, day=day, user_id=user.id)
        db.session.add(menu)
    for field in CanteenMenu.FIELDS:
        if field in data:
            setattr(menu, field, (data.get(field) or "").strip() or None)
    menu.user_id = user.id
    db.session.commit()
    return jsonify({"data": menu.to_dict()})


canteen_bp.add_url_rule("/addMenu", view_func=edit_menu, methods=["POST"], endpoint="add_menu")


@canteen_bp.post("/deleteMenu")
@login_required(CANTEEN, DIRECTOR)
def delete_menu(user):
    menu = CanteenMenu.query.filter_by(residence_id=user.residence_id, day=(payload().get("day") or "").lower()).first()
    if not menu:
        return error("No menu for this day", 404)
    db.session.delete(menu)
    db.session.commit()
    return jsonify({"message": "Menu cleared"})


# ---- maintenance ----------------------------------------------------------------------------------------------

def _ticket(t):
    return t.to_dict(db.session.get(User, t.user_id), db.session.get(User, t.assigned_to) if t.assigned_to else None)


@maintenance_bp.post("/submit")
@login_required()
def submit_ticket(user):
    data = payload()
    title, location, description = ((data.get(k) or "").strip() for k in ("issue_title", "location", "description"))
    if not title or not location or not description:
        return error("Issue title, location and description are required")
    category = data.get("category") if data.get("category") in MAINTENANCE_CATEGORIES else "other"
    t = MaintenanceRequest(user_id=user.id, residence_id=user.residence_id, issue_title=title, location=location,
                           description=description, category=category,
                           contact_information=(data.get("contact_information") or "").strip() or None)
    db.session.add(t)
    db.session.commit()
    return jsonify({"message": "Maintenance request submitted", "data": _ticket(t)}), 201


@maintenance_bp.get("/mine")
@login_required()
def my_tickets(user):
    rows = MaintenanceRequest.query.filter_by(user_id=user.id).order_by(MaintenanceRequest.created_at.desc()).all()
    return jsonify({"data": [_ticket(t) for t in rows], "categories": list(MAINTENANCE_CATEGORIES)})


@maintenance_bp.get("/getAll")
@login_required(MAINTENANCE, DIRECTOR, ADMINISTRATION)
def all_tickets(user):
    status = request.args.get("status", "active")
    q = MaintenanceRequest.query.filter_by(residence_id=user.residence_id)
    if status == "active":
        q = q.filter(MaintenanceRequest.status.in_(("open", "in_progress")))
    elif status in ("open", "in_progress", "resolved"):
        q = q.filter_by(status=status)
    rows = q.order_by(MaintenanceRequest.created_at.asc()).all()
    return jsonify({"data": [_ticket(t) for t in rows]})


@maintenance_bp.post("/<ticket_id>/status")
@login_required(MAINTENANCE, DIRECTOR)
def set_status(user, ticket_id):
    t = db.session.get(MaintenanceRequest, ticket_id)
    if not t or t.residence_id != user.residence_id:
        return error("Request not found", 404)
    data = payload()
    status = data.get("status")
    if status not in ("open", "in_progress", "resolved"):
        return error("Unknown status")
    t.status = status
    if status == "in_progress" and not t.assigned_to:
        t.assigned_to = user.id
    if "note" in data:
        t.resolution_note = (data.get("note") or "").strip() or None
    db.session.commit()
    return jsonify({"data": _ticket(t)})


# ---- rooms and swaps ------------------------------------------------------------------------------------------

def _occupancy(residence_id):
    rows = (db.session.query(User.room_id, func.count(User.id)).filter(User.room_id.isnot(None), User.active.is_(True))
            .group_by(User.room_id).all())
    return dict(rows)


@rooms_bp.get("/getRooms")
@login_required()
def get_rooms(user):
    occ = _occupancy(user.residence_id)
    q = Room.query.filter_by(residence_id=user.residence_id)
    if (bloc := request.args.get("bloc")):
        q = q.filter_by(bloc=bloc)
    if (level := request.args.get("level", type=int)) is not None:
        q = q.filter_by(level=level)
    rooms = q.order_by(Room.bloc, Room.level, Room.room_number).all()
    data = [r.to_dict(occupants=occ.get(r.id, 0)) for r in rooms if r.id != user.room_id]
    if request.args.get("available") == "1":
        data = [r for r in data if r["available"]]
    blocs = sorted({r.bloc for r in Room.query.filter_by(residence_id=user.residence_id).all()})
    return jsonify({"data": data, "blocs": blocs})


@rooms_bp.get("/<room_id>/occupants")
@login_required()
def room_occupants(user, room_id):
    room = db.session.get(Room, room_id)
    if not room or room.residence_id != user.residence_id:
        return error("Room not found", 404)
    return jsonify({"data": [u.public() for u in User.query.filter_by(room_id=room.id, active=True).all()]})


def _swap_dict(s):
    req, other = db.session.get(User, s.requester_user_id), db.session.get(User, s.requested_user_id)
    r1, r2 = db.session.get(Room, s.requester_room_id), db.session.get(Room, s.requested_room_id)
    return {"id": s.id, "status": s.status, "message": s.message, "created_at": s.created_at.isoformat(timespec="seconds"),
            "requester": req.public() if req else None, "requested": other.public() if other else None,
            "requester_room": r1.to_dict() if r1 else None, "requested_room": r2.to_dict() if r2 else None}


@swap_bp.post("/request-room-swap")
@login_required(STUDENT)
def request_swap(user):
    """Move to a room with a free bed directly, or ask an occupant of a full room to swap."""
    data = payload()
    if not user.room_id:
        return error("You do not have a room yet")
    room = None
    if data.get("room_id"):
        room = db.session.get(Room, data["room_id"])
    elif data.get("bloc") and data.get("room_number"):
        room = Room.query.filter_by(residence_id=user.residence_id, bloc=str(data["bloc"]),
                                    level=int(data.get("level") or 0), room_number=int(data["room_number"])).first()
    if not room or room.residence_id != user.residence_id:
        return error("Room not found", 404)
    if room.id == user.room_id:
        return error("This is already your room")
    occupants = User.query.filter_by(room_id=room.id, active=True).all()
    if len(occupants) < room.capacity:
        user.room_id = room.id
        db.session.commit()
        return jsonify({"message": f"You moved to {room.label}", "moved": True})
    target_id = data.get("requested_user_id") or occupants[0].id
    target = next((o for o in occupants if o.id == target_id), None)
    if not target:
        return error("This student does not live in that room")
    if RoomSwapRequest.query.filter_by(requester_user_id=user.id, requested_room_id=room.id, status="pending").first():
        return error("You already asked to swap with this room", 409)
    s = RoomSwapRequest(requester_user_id=user.id, requested_user_id=target.id, requester_room_id=user.room_id,
                        requested_room_id=room.id, message=(data.get("message") or "").strip()[:300] or None)
    db.session.add(s)
    db.session.commit()
    return jsonify({"message": f"Swap request sent to {target.first_name}", "moved": False, "data": _swap_dict(s)}), 201


@swap_bp.get("/get-room-swap-requests")
@login_required()
def my_swaps(user):
    incoming = RoomSwapRequest.query.filter_by(requested_user_id=user.id).order_by(RoomSwapRequest.created_at.desc()).all()
    outgoing = RoomSwapRequest.query.filter_by(requester_user_id=user.id).order_by(RoomSwapRequest.created_at.desc()).all()
    return jsonify({"incoming": [_swap_dict(s) for s in incoming], "outgoing": [_swap_dict(s) for s in outgoing]})


@swap_bp.post("/accept-room-swap/<request_id>")
@login_required(STUDENT)
def accept_swap(user, request_id):
    s = db.session.get(RoomSwapRequest, request_id)
    if not s or s.requested_user_id != user.id or s.status != "pending":
        return error("Request not found", 404)
    requester = db.session.get(User, s.requester_user_id)
    # Rooms may have changed since the request was sent.
    if requester.room_id != s.requester_room_id or user.room_id != s.requested_room_id:
        s.status = "expired"
        db.session.commit()
        return error("One of you has changed rooms since; the request expired", 409)
    requester.room_id, user.room_id = s.requested_room_id, s.requester_room_id
    s.status = "accepted"
    # Other pending requests involving either room are no longer valid.
    RoomSwapRequest.query.filter(RoomSwapRequest.id != s.id, RoomSwapRequest.status == "pending",
                                 (RoomSwapRequest.requester_user_id.in_((user.id, requester.id))) |
                                 (RoomSwapRequest.requested_user_id.in_((user.id, requester.id)))
                                 ).update({"status": "expired"}, synchronize_session=False)
    db.session.commit()
    return jsonify({"message": "Rooms swapped", "data": _swap_dict(s)})


@swap_bp.post("/refuse-room-swap/<request_id>")
@login_required()
def refuse_swap(user, request_id):
    s = db.session.get(RoomSwapRequest, request_id)
    if not s or s.status != "pending":
        return error("Request not found", 404)
    if user.id == s.requested_user_id or user.role in (ADMINISTRATION, DIRECTOR):
        s.status = "rejected"
    elif user.id == s.requester_user_id:
        s.status = "cancelled"
    else:
        return error("You cannot change this request", 403)
    db.session.commit()
    return jsonify({"message": "Request closed", "data": _swap_dict(s)})


@swap_bp.get("/get_workers_requests")
@login_required(ADMINISTRATION, DIRECTOR, MAINTENANCE)
def workers_requests(user):
    """The original endpoint: maintenance staff get open tickets, administration gets swap requests."""
    if user.role == MAINTENANCE:
        rows = MaintenanceRequest.query.filter_by(residence_id=user.residence_id, status="open").all()
        return jsonify({"data": [_ticket(t) for t in rows]})
    rows = (RoomSwapRequest.query.join(User, User.id == RoomSwapRequest.requester_user_id)
            .filter(User.residence_id == user.residence_id).order_by(RoomSwapRequest.created_at.desc()).limit(100).all())
    return jsonify({"data": [_swap_dict(s) for s in rows]})


# ---- director overview ----------------------------------------------------------------------------------------

@dashboard_bp.get("/overview")
@login_required(DIRECTOR, ADMINISTRATION)
def overview(user):
    rid = user.residence_id
    rooms = Room.query.filter_by(residence_id=rid).all()
    occ = _occupancy(rid)
    beds = sum(r.capacity for r in rooms)
    occupied = sum(min(occ.get(r.id, 0), r.capacity) for r in rooms)
    tickets = MaintenanceRequest.query.filter_by(residence_id=rid).all()
    week_ago = utcnow() - timedelta(days=7)
    resolved = [t for t in tickets if t.status == "resolved"]
    hours = [(t.updated_at - t.created_at).total_seconds() / 3600 for t in resolved]
    by_bloc = Counter()
    beds_by_bloc = Counter()
    for r in rooms:
        beds_by_bloc[r.bloc] += r.capacity
        by_bloc[r.bloc] += min(occ.get(r.id, 0), r.capacity)
    return jsonify({
        "students": User.query.filter_by(residence_id=rid, role=STUDENT, active=True).count(),
        "staff": User.query.filter(User.residence_id == rid, User.role != STUDENT).count(),
        "rooms": len(rooms), "beds": beds, "occupied_beds": occupied,
        "occupancy_by_bloc": [{"bloc": b, "occupied": by_bloc[b], "beds": beds_by_bloc[b]} for b in sorted(beds_by_bloc)],
        "maintenance": {
            "open": sum(1 for t in tickets if t.status == "open"),
            "in_progress": sum(1 for t in tickets if t.status == "in_progress"),
            "resolved": len(resolved),
            "new_this_week": sum(1 for t in tickets if t.created_at >= week_ago),
            "avg_resolution_hours": round(sum(hours) / len(hours), 1) if hours else None,
            "by_category": [{"category": c, "count": n} for c, n in Counter(t.category for t in tickets).most_common()],
        },
        "pending_swaps": RoomSwapRequest.query.join(User, User.id == RoomSwapRequest.requester_user_id)
        .filter(User.residence_id == rid, RoomSwapRequest.status == "pending").count(),
        "upcoming_events": Event.query.filter(Event.residence_id == rid, Event.deleted.is_(False),
                                              Event.starts_at >= utcnow()).count(),
        "open_lost_items": LostItem.query.filter_by(residence_id=rid, deleted=False, resolved=False).count(),
    })
