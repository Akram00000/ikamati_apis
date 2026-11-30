import io

import pytest

from ikamati import create_app
from ikamati.config import TestConfig
from ikamati.extensions import db
from ikamati.models import Room, User

PW = "Demo1234"


@pytest.fixture()
def client(tmp_path):
    class Cfg(TestConfig):
        UPLOAD_DIR = str(tmp_path)
    app = create_app(Cfg)
    with app.test_client() as c, app.app_context():
        yield c
        db.session.remove()


def login(client, uid, pw=PW):
    r = client.post("/api/auth/login", json={"id": uid, "password": pw})
    assert r.status_code == 200, r.get_json()
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def test_login_and_profile(client):
    assert client.post("/api/auth/login", json={"id": "20260001", "password": "wrong"}).status_code == 401
    h = login(client, "20260001")
    p = client.get("/api/profile/getProfile", headers=h).get_json()
    assert p["room"]["bloc"] == "A" and p["residence"]["name"]
    assert not {"password", "password_hash", "encrypted_password"} & set(p)


def test_feed_permissions(client):
    student, admin = login(client, "20260001"), login(client, "S0002")
    assert client.get("/api/announcements/getAll", headers=student).get_json()["total"] >= 5
    assert client.post("/api/announcements/add", data={"text": "hi"}, headers=student).status_code == 403
    r = client.post("/api/announcements/add", data={"text": "Exam timetable posted",
                                                     "image": (io.BytesIO(b"\x89PNG..."), "t.png")},
                    headers=admin, content_type="multipart/form-data")
    assert r.status_code == 201 and r.get_json()["data"]["image"].startswith("/uploads/")
    events = client.get("/api/events/getAll", headers=student).get_json()["data"]
    assert events and all(e["starts_at"] for e in events)
    r = client.post(f"/api/events/{events[0]['id']}/attend", headers=student).get_json()["data"]
    assert r["me_going"] is not events[0]["me_going"]
    r = client.post("/api/lost_items/add", json={"text": "Lost my keys", "kind": "lost"}, headers=student)
    assert r.status_code == 201


def test_canteen_menu(client):
    student, chef = login(client, "20260001"), login(client, "S0003")
    week = client.get("/api/canteen/getMenu", headers=student).get_json()
    assert len(week["data"]) == 7 and week["can_edit"] is False
    assert client.post("/api/canteen/editMenu", json={"day": "monday"}, headers=student).status_code == 403
    r = client.post("/api/canteen/editMenu", json={"day": "monday", "lunch_main_meal": "Couscous"}, headers=chef)
    assert r.get_json()["data"]["lunch"]["main_meal"] == "Couscous"


def test_maintenance_flow(client):
    student, tech = login(client, "20260001"), login(client, "S0004")
    r = client.post("/api/maintenance/submit", json={"issue_title": "Door lock", "location": "A12",
                                                     "description": "The lock is stuck", "category": "furniture"},
                    headers=student)
    tid = r.get_json()["data"]["id"]
    queue = client.get("/api/maintenance/getAll", headers=tech).get_json()["data"]
    assert any(t["id"] == tid for t in queue)
    assert client.get("/api/maintenance/getAll", headers=student).status_code == 403
    r = client.post(f"/api/maintenance/{tid}/status", json={"status": "resolved", "note": "Lock replaced"}, headers=tech)
    assert r.get_json()["data"]["status"] == "resolved"
    mine = client.get("/api/maintenance/mine", headers=student).get_json()["data"]
    assert next(t for t in mine if t["id"] == tid)["resolution_note"] == "Lock replaced"


def test_room_swap(client):
    yasmine, amine = login(client, "20260001"), login(client, "20260002")
    incoming = client.get("/api/room_swap/get-room-swap-requests", headers=yasmine).get_json()["incoming"]
    req = next(s for s in incoming if s["status"] == "pending")
    r = client.post(f"/api/room_swap/accept-room-swap/{req['id']}", headers=yasmine)
    assert r.status_code == 200
    assert db.session.get(User, "20260001").room_id == req["requester_room"]["id"]
    # Amine's other pending request (towards his old room) expired with the swap.
    assert all(s["status"] != "pending" for s in
               client.get("/api/room_swap/get-room-swap-requests", headers=amine).get_json()["incoming"])
    free = client.get("/api/rooms/getRooms?available=1", headers=amine).get_json()["data"][0]
    r = client.post("/api/room_swap/request-room-swap", json={"room_id": free["id"]}, headers=amine)
    assert r.get_json()["moved"] is True


def test_director_accounts(client):
    director = login(client, "S0001")
    r = client.post("/api/auth/add-worker", json={"first_name": "Omar", "last_name": "Test", "role": "maintenance"},
                    headers=director)
    assert r.status_code == 201
    created = r.get_json()
    new = login(client, created["user"]["id"], created["initial_password"])
    assert client.get("/api/profile/getProfile", headers=new).get_json()["must_change_password"] is True
    users = client.get("/api/auth/get-all-users", headers=director).get_json()["users"]
    assert users and all("password" not in u for u in users)
    student = login(client, "20260001")
    assert client.post("/api/auth/add-worker", json={"first_name": "x", "last_name": "y"}, headers=student).status_code == 403
    overview = client.get("/api/dashboard/overview", headers=director).get_json()
    assert overview["beds"] >= overview["occupied_beds"] > 0
    assert Room.query.count() == overview["rooms"]
