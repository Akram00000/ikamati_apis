"""Fictional demo residence. Every demo account uses the password Demo1234.

  20260001   student (Bloc A, room 12)        S0001  director
  20260002   student (Bloc A, room 14)        S0002  administration
                                              S0003  canteen manager
                                              S0004  maintenance technician
"""
import random
from datetime import timedelta

from .extensions import bcrypt, db
from .models import (ADMINISTRATION, CANTEEN, DIRECTOR, MAINTENANCE, STUDENT, Announcement, CanteenMenu, Event,
                     EventAttendee, LostItem, MaintenanceRequest, Residence, Room, RoomSwapRequest, User, utcnow)

DEMO_PASSWORD = "Demo1234"
FIRST = ["Amine", "Yasmine", "Karim", "Lina", "Walid", "Sara", "Nassim", "Imane", "Rayan", "Meriem", "Sofiane", "Ines",
         "Bilal", "Aya", "Mehdi", "Nour", "Hamza", "Rania", "Anis", "Lydia", "Islem", "Dounia", "Yacine", "Selma"]
LAST = ["Belkacem", "Haddad", "Mansouri", "Saidi", "Bouzid", "Cherif", "Kaci", "Ziani", "Benali", "Rahmani",
        "Toumi", "Messaoudi", "Hamidi", "Brahimi", "Larbi", "Ouali"]
UNIS = ["ENSIA", "USTHB", "ESI", "ENP", "University of Algiers 1"]

MENUS = [
    ("Msemen with honey", "Croissant, yoghurt", "Grilled chicken", "Mixed salad", "Rice with vegetables", "Orange",
     "Kefta", "Tomato salad", "Chorba frik", "Flan"),
    ("Bread, butter, jam", "Madeleines", "Fish fillet", "Carrot salad", "Mashed potatoes", "Apple",
     "Omelette", "Green salad", "Lentil soup", "Yoghurt"),
    ("Baghrir", "Milk coffee", "Beef stew", "Beetroot salad", "Couscous", "Banana",
     "Chicken skewers", "Coleslaw", "Pasta gratin", "Cream dessert"),
    ("Bread and cheese", "Fruit juice", "Chicken tajine", "Cucumber salad", "Fries", "Pear",
     "Sardines", "Mechouia", "Rice", "Orange"),
    ("Matlou with olive oil", "Tea", "Lamb with peas", "Mixed salad", "Bread", "Watermelon",
     "Pizza slice", "Green salad", "Vegetable soup", "Biscuits"),
    ("Pancakes", "Hot chocolate", "Roast chicken", "Rice salad", "Potato gratin", "Ice cream",
     "Hmiss", "Bread", "Harira", "Dates"),
    ("Brunch: eggs, cheese, olives", "Orange juice", "Rechta", "Carrot salad", "Chicken sauce", "Kalbelouz",
     "Sandwiches", "Coleslaw", "Lentils", "Apple"),
]

ANNOUNCEMENTS = [
    ("Water will be cut in Bloc B on Thursday from 9:00 to 13:00 for pipe repairs. Please plan accordingly.", True),
    ("Residence cards for the second semester are ready. Collect yours at the administration office with your student ID.", False),
    ("Reminder: visitors must leave the residence by 20:00. Thank you for keeping the residence safe.", False),
    ("The study room on the ground floor of Bloc A is now open 24/7 during exams.", True),
    ("Laundry machines in Bloc C have been replaced. The booking sheet is at the reception.", False),
    ("The bus to the university now leaves at 7:15 and 7:45 from the main gate.", False),
]
EVENTS = [
    ("Football tournament", "sport", "Teams of 7 from each bloc. Register at the sports office before Monday.", "Residence stadium", 5),
    ("Ramadan iftar together", "religious", "Shared iftar in the main hall, organised with the canteen team.", "Main hall", 9),
    ("CV and LinkedIn workshop", "academic", "Alumni from local companies review your CV and give interview tips.", "Study room, Bloc A", 3),
    ("Movie night", "cultural", "Outdoor screening, popcorn offered. Vote for the film at the reception.", "Garden", 12),
    ("Chess club", "social", "Weekly meeting, all levels welcome. Boards provided.", "Common room, Bloc C", 2),
    ("Blood donation day", "social", "In partnership with the regional hospital. Bring your ID.", "Infirmary", 16),
]
LOST = [("lost", "Black wallet with my residence card inside", "Canteen"),
        ("found", "Blue umbrella found near the bus stop", "Main gate"),
        ("lost", "Casio scientific calculator, name written on the back", "Study room"),
        ("found", "Set of keys with a red key ring", "Bloc B stairs"),
        ("lost", "AirPods case (white)", "Laundry room")]
TICKETS = [
    ("Leaking sink", "plumbing", "The sink in my room leaks under the cabinet; the floor is wet every morning."),
    ("No hot water", "plumbing", "Showers on the second floor have had no hot water since yesterday."),
    ("Broken desk lamp", "electricity", "The desk lamp socket sparks when I plug anything in."),
    ("Heater not working", "heating", "The radiator stays cold even when turned to the maximum."),
    ("Wardrobe door off its hinge", "furniture", "The left wardrobe door fell off; one hinge screw is missing."),
    ("Wi-Fi drops every evening", "internet", "Connection cuts between 20:00 and 23:00 on level 3 of Bloc A."),
    ("Window does not close", "furniture", "The window handle is broken so the window stays half open."),
]


def seed_if_empty():
    if Residence.query.first():
        return
    seed()


def seed():
    random.seed(11)
    now = utcnow()
    pw = bcrypt.generate_password_hash(DEMO_PASSWORD).decode()
    res = Residence(name="Résidence universitaire El Djazair (demo)", city="Algiers")
    db.session.add(res)
    db.session.flush()

    rooms = []
    for bloc in "ABC":
        for level in range(1, 4):
            for n in range(1, 11):
                rooms.append(Room(residence_id=res.id, bloc=bloc, level=level, room_number=level * 10 + n,
                                  capacity=2 if n % 3 == 0 else 1))
    db.session.add_all(rooms)
    db.session.flush()

    staff = [
        User(id="S0001", first_name="Nadia", last_name="Bensalem", role=DIRECTOR),
        User(id="S0002", first_name="Farid", last_name="Zerrouki", role=ADMINISTRATION),
        User(id="S0003", first_name="Rachid", last_name="Amrani", role=CANTEEN),
        User(id="S0004", first_name="Kamel", last_name="Djebbar", role=MAINTENANCE),
    ]
    for u in staff:
        u.password_hash, u.residence_id = pw, res.id
    db.session.add_all(staff)

    room_a12 = next(r for r in rooms if r.bloc == "A" and r.room_number == 12)
    room_a14 = next(r for r in rooms if r.bloc == "A" and r.room_number == 14)
    students = [
        User(id="20260001", first_name="Yasmine", last_name="Kaci", room_id=room_a12.id, university="ENSIA", phone="0550 12 34 56"),
        User(id="20260002", first_name="Amine", last_name="Haddad", room_id=room_a14.id, university="USTHB"),
    ]
    free_rooms = [r for r in rooms if r.id not in (room_a12.id, room_a14.id)]
    random.shuffle(free_rooms)
    beds = [r for r in free_rooms for _ in range(r.capacity)]
    for i, room in enumerate(beds[:68]):
        students.append(User(id=f"2026{i + 3:04d}", first_name=random.choice(FIRST), last_name=random.choice(LAST),
                             room_id=room.id, university=random.choice(UNIS),
                             created_at=now - timedelta(days=random.randint(10, 300))))
    for s in students:
        s.password_hash, s.residence_id, s.role = pw, res.id, STUDENT
    db.session.add_all(students)
    db.session.flush()

    for d, values in zip(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"), MENUS):
        db.session.add(CanteenMenu(residence_id=res.id, day=d, user_id="S0003", **dict(zip(CanteenMenu.FIELDS, values))))

    for i, (text, pinned) in enumerate(ANNOUNCEMENTS):
        db.session.add(Announcement(user_id=random.choice(["S0001", "S0002"]), residence_id=res.id, text=text,
                                    pinned=pinned, created_at=now - timedelta(days=i * 2 + 1, hours=random.randint(0, 8))))

    for name, cat, desc, where, in_days in EVENTS:
        e = Event(user_id="S0002", residence_id=res.id, name=name, category=cat, description=desc, location=where,
                  starts_at=(now + timedelta(days=in_days)).replace(hour=random.choice([14, 17, 18, 20]), minute=0, second=0),
                  created_at=now - timedelta(days=random.randint(1, 6)))
        db.session.add(e)
        db.session.flush()
        for s in random.sample(students, k=random.randint(4, 22)):
            db.session.add(EventAttendee(event_id=e.id, user_id=s.id))
    db.session.add(Event(user_id="S0002", residence_id=res.id, name="Welcome evening", category="social",
                         description="Meet your neighbours and the residence staff.", location="Main hall",
                         starts_at=now - timedelta(days=40), created_at=now - timedelta(days=50)))

    for i, (kind, text, where) in enumerate(LOST):
        db.session.add(LostItem(user_id=random.choice(students).id, residence_id=res.id, kind=kind, text=text,
                                location=where, created_at=now - timedelta(days=i, hours=random.randint(1, 20))))

    for i, (title, cat, desc) in enumerate(TICKETS):
        author = students[i % 5]
        room = next(r for r in rooms if r.id == author.room_id)
        status = ["open", "open", "in_progress", "resolved", "resolved", "open", "in_progress"][i]
        created = now - timedelta(days=i * 3 + 1, hours=random.randint(0, 10))
        db.session.add(MaintenanceRequest(
            user_id=author.id, residence_id=res.id, issue_title=title, category=cat, description=desc,
            location=room.label, status=status, created_at=created,
            updated_at=created + timedelta(hours=random.randint(4, 60)),
            assigned_to="S0004" if status != "open" else None,
            resolution_note="Replaced the faulty part." if status == "resolved" else None))

    # Amine asked Yasmine to swap rooms; another student asked Amine.
    db.session.add(RoomSwapRequest(requester_user_id="20260002", requested_user_id="20260001",
                                   requester_room_id=room_a14.id, requested_room_id=room_a12.id,
                                   message="Your room is closer to my friends on level 1, would you swap?",
                                   created_at=now - timedelta(days=1)))
    other = students[5]
    db.session.add(RoomSwapRequest(requester_user_id=other.id, requested_user_id="20260002",
                                   requester_room_id=other.room_id, requested_room_id=room_a14.id,
                                   created_at=now - timedelta(hours=5)))
    db.session.commit()
