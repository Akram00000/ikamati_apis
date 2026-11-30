# Ikamati Residence Management API

Flask backend of a mobile app for university residence life: room listings and swap requests, maintenance tickets, canteen menus, announcements, events and lost items, with a separate queue for residence staff.

## Demo

Use the phone UI wired to a mock API; every action shows the request it would send to the real endpoints.

[Open the case study and interactive demo](https://portfolio-main-akram00000s-projects.vercel.app/work/ikamati)

## Key concepts

- **Modular API:** one Flask blueprint per domain (rooms, maintenance, room swaps, canteen, events, lost items).
- **Authentication and scoping:** JWT authentication with role-based access; queries are scoped to the student's residence.
- **Two-sided workflows:** students file tickets and requests, residence staff review and resolve them.

## Tech stack

Python · Flask · Supabase (PostgreSQL) · JWT · Flutter
