# Ikamati: university residence life

Ikamati brings everything about life in a university residence into one app: the canteen menu, announcements and events, repair requests, room swaps and lost & found, for students and residence staff.

| Folder | What it is |
| --- | --- |
| `backend/` | Flask REST API (SQLAlchemy, JWT with refresh tokens, role-based access, image uploads), tests and fictional demo data |
| `frontend/` | Mobile-first React + TypeScript + Tailwind app (bottom tab bar on phones, sidebar on desktop) |

Roles: student, director, administration, canteen, maintenance.

## Features

- **Rooms and swaps:** see your room and roommates, browse rooms by bloc, move into a free bed, or ask an occupant to swap; they accept or decline and the rooms are exchanged.
- **Repairs:** students report problems by category; technicians work a queue (open, in progress, resolved) and leave a note the student sees.
- **Canteen:** weekly breakfast, lunch and dinner menu, edited by the canteen team.
- **News:** announcements (pinned, with photos) and events (categories, "I'm going").
- **Lost & found:** lost or found posts with photos, marked as returned.
- **Director overview:** occupancy by bloc, repairs by category, swap activity, accounts (create with a one-time temporary password, reset, disable).

Passwords are stored as bcrypt hashes; generated passwords are shown once and must be changed at first sign-in.

## Run it

```bash
docker build -t ikamati . && docker run -p 7860:7860 -e JWT_SECRET_KEY=change-me ikamati
```

Or without Docker (Python 3.10+, Node 18+):

```bash
cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && python run.py
cd frontend && npm install && npm run dev      # http://localhost:5173, API proxied to :5000
```

Demo accounts (password `Demo1234`): `20260001` student, `S0001` director, `S0002` administration, `S0003` canteen, `S0004` maintenance. All data is fictional.

## Tests

```bash
cd backend && pytest
```

## Tech stack

Python · Flask · SQLAlchemy · Flask-JWT-Extended · pytest · React · TypeScript · Tailwind CSS · Recharts · Vite · Docker
