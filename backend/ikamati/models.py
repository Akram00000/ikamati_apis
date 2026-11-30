"""Data model, mirroring the original Supabase tables.

Roles: student, director, administration, canteen, maintenance.
"""
import uuid
from datetime import datetime, timezone

from .extensions import db

STUDENT, DIRECTOR, ADMINISTRATION, CANTEEN, MAINTENANCE = "student", "director", "administration", "canteen", "maintenance"
STAFF_ROLES = (DIRECTOR, ADMINISTRATION, CANTEEN, MAINTENANCE)
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _uuid():
    return str(uuid.uuid4())


def _iso(v):
    return v.isoformat(timespec="seconds") if v else None


class Residence(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    name = db.Column(db.String(120), nullable=False, unique=True)
    city = db.Column(db.String(80))

    def to_dict(self):
        return {"id": self.id, "name": self.name, "city": self.city}


class Room(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"), nullable=False)
    bloc = db.Column(db.String(10), nullable=False)
    level = db.Column(db.Integer, nullable=False)
    room_number = db.Column(db.Integer, nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    __table_args__ = (db.UniqueConstraint("residence_id", "bloc", "level", "room_number"),)

    @property
    def label(self):
        return f"Bloc {self.bloc} · Level {self.level} · Room {self.room_number}"

    def to_dict(self, occupants=None):
        data = {"id": self.id, "residence_id": self.residence_id, "bloc": self.bloc, "level": self.level,
                "room_number": self.room_number, "capacity": self.capacity, "label": self.label}
        if occupants is not None:
            data["occupants"] = occupants
            data["available"] = occupants < self.capacity
        return data


class User(db.Model):
    __tablename__ = "users"
    # The student or staff ID printed on the residence card is the login.
    id = db.Column(db.String(20), primary_key=True)
    first_name = db.Column(db.String(60), nullable=False)
    last_name = db.Column(db.String(60), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=STUDENT)
    password_hash = db.Column(db.String(128), nullable=False)
    must_change_password = db.Column(db.Boolean, nullable=False, default=False)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"))
    room_id = db.Column(db.String(36), db.ForeignKey("room.id"))
    profilepic = db.Column(db.String(300))
    phone = db.Column(db.String(30))
    university = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    active = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def name(self):
        return f"{self.first_name} {self.last_name}"

    def public(self):
        return {"id": self.id, "first_name": self.first_name, "last_name": self.last_name, "role": self.role,
                "profile_picture": self.profilepic}


class Announcement(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"), nullable=False)
    text = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(300))
    pinned = db.Column(db.Boolean, nullable=False, default=False)
    deleted = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self, author):
        return {"id": self.id, "text": self.text, "image": self.image, "pinned": self.pinned,
                "created_at": _iso(self.created_at), "user": author.public() if author else None}


class Event(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"), nullable=False)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    category = db.Column(db.String(40), nullable=False)
    location = db.Column(db.String(160))
    starts_at = db.Column(db.DateTime, nullable=False)
    image = db.Column(db.String(300))
    deleted = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self, author, going=0, me_going=False):
        return {"id": self.id, "name": self.name, "description": self.description, "category": self.category,
                "location": self.location, "starts_at": _iso(self.starts_at), "image": self.image,
                "created_at": _iso(self.created_at), "user": author.public() if author else None,
                "going": going, "me_going": me_going}


class EventAttendee(db.Model):
    event_id = db.Column(db.String(36), db.ForeignKey("event.id"), primary_key=True)
    user_id = db.Column(db.String(20), db.ForeignKey("users.id"), primary_key=True)


class LostItem(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"), nullable=False)
    kind = db.Column(db.String(10), nullable=False, default="lost")  # lost / found
    text = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(160))
    image = db.Column(db.String(300))
    resolved = db.Column(db.Boolean, nullable=False, default=False)
    deleted = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self, author):
        return {"id": self.id, "kind": self.kind, "text": self.text, "location": self.location, "image": self.image,
                "resolved": self.resolved, "created_at": _iso(self.created_at),
                "user": author.public() if author else None}


class CanteenMenu(db.Model):
    """One row per residence and weekday; meals are breakfast, lunch and dinner."""
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"), nullable=False)
    day = db.Column(db.String(10), nullable=False)
    user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    breakfast_main_meal = db.Column(db.String(160))
    breakfast_cakes = db.Column(db.String(160))
    lunch_protein = db.Column(db.String(160))
    lunch_salad = db.Column(db.String(160))
    lunch_main_meal = db.Column(db.String(160))
    lunch_dessert = db.Column(db.String(160))
    dinner_protein = db.Column(db.String(160))
    dinner_salad = db.Column(db.String(160))
    dinner_main_meal = db.Column(db.String(160))
    dinner_dessert = db.Column(db.String(160))
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    __table_args__ = (db.UniqueConstraint("residence_id", "day"),)

    FIELDS = ("breakfast_main_meal", "breakfast_cakes", "lunch_protein", "lunch_salad", "lunch_main_meal",
              "lunch_dessert", "dinner_protein", "dinner_salad", "dinner_main_meal", "dinner_dessert")

    def to_dict(self):
        return {
            "day": self.day,
            "updated_at": _iso(self.updated_at),
            "breakfast": {"main_meal": self.breakfast_main_meal, "cakes": self.breakfast_cakes},
            "lunch": {"protein": self.lunch_protein, "salad": self.lunch_salad, "main_meal": self.lunch_main_meal,
                      "dessert": self.lunch_dessert},
            "dinner": {"protein": self.dinner_protein, "salad": self.dinner_salad, "main_meal": self.dinner_main_meal,
                       "dessert": self.dinner_dessert},
        }


class MaintenanceRequest(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    residence_id = db.Column(db.String(36), db.ForeignKey("residence.id"), nullable=False)
    issue_title = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(40), nullable=False, default="other")
    location = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    contact_information = db.Column(db.String(160))
    status = db.Column(db.String(20), nullable=False, default="open")  # open / in_progress / resolved
    assigned_to = db.Column(db.String(20), db.ForeignKey("users.id"))
    resolution_note = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self, author=None, worker=None):
        return {"id": self.id, "issue_title": self.issue_title, "category": self.category, "location": self.location,
                "description": self.description, "contact_information": self.contact_information,
                "status": self.status, "resolution_note": self.resolution_note,
                "created_at": _iso(self.created_at), "updated_at": _iso(self.updated_at),
                "user": author.public() if author else None, "assigned_to": worker.public() if worker else None}


class RoomSwapRequest(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    requester_user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    requested_user_id = db.Column(db.String(20), db.ForeignKey("users.id"), nullable=False)
    requester_room_id = db.Column(db.String(36), db.ForeignKey("room.id"), nullable=False)
    requested_room_id = db.Column(db.String(36), db.ForeignKey("room.id"), nullable=False)
    message = db.Column(db.String(300))
    # pending -> accepted by the occupant -> approved by the administration (rooms are swapped then); or rejected.
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
