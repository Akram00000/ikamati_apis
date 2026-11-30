from .auth import bp as auth, profile_bp as profile
from .feed import announcements_bp as announcements, events_bp as events, lost_bp as lost_items
from .services import (canteen_bp as canteen, dashboard_bp as dashboard, maintenance_bp as maintenance,
                       rooms_bp as rooms, swap_bp as room_swap)

# Same URL prefixes as the original API.
BLUEPRINTS = [
    (auth, "/api/auth"),
    (profile, "/api/profile"),
    (announcements, "/api/announcements"),
    (events, "/api/events"),
    (lost_items, "/api/lost_items"),
    (canteen, "/api/canteen"),
    (maintenance, "/api/maintenance"),
    (rooms, "/api/rooms"),
    (room_swap, "/api/room_swap"),
    (dashboard, "/api/dashboard"),
]
