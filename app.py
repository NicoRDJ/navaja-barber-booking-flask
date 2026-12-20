"""Booking app for a fictional barber shop: Flask + SQLite, no double bookings."""
import hmac
import os
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta

from flask import Flask, Response, g, jsonify, render_template, request

BARBERS = {"andres": "Andrés", "camila": "Camila", "julian": "Julián"}
SERVICES = {
    "cut": {"name": "Haircut", "price": 12, "slots": 1},
    "beard": {"name": "Beard shape", "price": 8, "slots": 1},
    "full": {"name": "Cut and beard", "price": 18, "slots": 2},
}
# 30 minute slots from 09:00 to 18:30.
SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 19) for m in (0, 30)]
SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
  id INTEGER PRIMARY KEY, barber TEXT, day TEXT, start TEXT,
  service TEXT, name TEXT, phone TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS taken (
  barber TEXT, day TEXT, slot TEXT, booking_id INTEGER REFERENCES bookings(id),
  PRIMARY KEY (barber, day, slot)
);
"""


class BookingError(ValueError):
    pass


def parse_day(text, today):
    try:
        day = date.fromisoformat(text)
    except (TypeError, ValueError):
        raise BookingError("Pick a valid date.") from None
    if not today <= day <= today + timedelta(days=60):
        raise BookingError("Pick a date within the next 60 days.")
    if day.weekday() == 6:
        raise BookingError("The shop is closed on Sundays.")
    return day


def first_open_day(moment):
    """Today, or the next day the shop can still take a booking."""
    day = moment.date()
    if moment.strftime("%H:%M") >= SLOTS[-1]:
        day += timedelta(days=1)
    return day + timedelta(days=1) if day.weekday() == 6 else day


def create_app(db_path="bookings.db", now=datetime.now):
    app = Flask(__name__)
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript(SCHEMA)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(db_path, timeout=10)
        return g.db

    @app.teardown_appcontext
    def close_db(_error):
        if "db" in g:
            g.pop("db").close()

    @app.get("/")
    def home():
        return render_template("index.html", barbers=BARBERS, services=SERVICES, today=first_open_day(now()).isoformat())

    @app.get("/api/day")
    def day_view():
        try:
            day = parse_day(request.args.get("date"), now().date())
        except BookingError as error:
            return jsonify(error=str(error)), 400
        rows = get_db().execute("SELECT barber, slot FROM taken WHERE day = ?", (day.isoformat(),))
        busy = {barber: [] for barber in BARBERS}
        for barber, slot in rows:
            busy[barber].append(slot)
        if day == now().date():
            past = [s for s in SLOTS if s <= now().strftime("%H:%M")]
            busy = {barber: sorted(set(taken + past)) for barber, taken in busy.items()}
        return jsonify(slots=SLOTS, busy=busy)

    @app.post("/api/bookings")
    def book():
        data = request.get_json(silent=True) or {}
        try:
            barber, service_id, start = data.get("barber"), data.get("service"), data.get("start")
            if barber not in BARBERS or service_id not in SERVICES or start not in SLOTS:
                raise BookingError("Pick a barber, a service and a time.")
            day = parse_day(data.get("date"), now().date())
            name = str(data.get("name", "")).strip()
            phone = re.sub(r"[^\d+]", "", str(data.get("phone", "")))
            if not 2 <= len(name) <= 60:
                raise BookingError("Tell us your name.")
            if not 7 <= len(phone) <= 16:
                raise BookingError("Enter a phone number we can reach you on.")
            first = SLOTS.index(start)
            needed = SLOTS[first : first + SERVICES[service_id]["slots"]]
            if len(needed) < SERVICES[service_id]["slots"]:
                raise BookingError("That service does not fit before closing time.")
            if day == now().date() and start <= now().strftime("%H:%M"):
                raise BookingError("That time has already passed.")
        except BookingError as error:
            return jsonify(error=str(error)), 400

        db = get_db()
        try:
            with db:  # one transaction: either every slot is reserved or none is
                booking_id = db.execute(
                    "INSERT INTO bookings (barber, day, start, service, name, phone) VALUES (?, ?, ?, ?, ?, ?)",
                    (barber, day.isoformat(), start, service_id, name, phone),
                ).lastrowid
                db.executemany(
                    "INSERT INTO taken VALUES (?, ?, ?, ?)",
                    [(barber, day.isoformat(), slot, booking_id) for slot in needed],
                )
        except sqlite3.IntegrityError:
            return jsonify(error="Someone just took that time. Pick another."), 409
        return jsonify(id=booking_id, barber=BARBERS[barber], service=SERVICES[service_id]["name"], date=day.isoformat(), start=start), 201

    @app.get("/admin")
    def admin():
        password = os.environ.get("ADMIN_PASSWORD")
        if not password:
            return "Set ADMIN_PASSWORD to enable the admin page.", 404
        auth = request.authorization
        if not auth or not hmac.compare_digest((auth.password or "").encode(), password.encode()):
            return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="Navaja"'})
        rows = get_db().execute(
            "SELECT day, start, barber, service, name, phone FROM bookings WHERE day >= ? ORDER BY day, start",
            (now().date().isoformat(),),
        ).fetchall()
        return render_template("admin.html", rows=rows, barbers=BARBERS, services=SERVICES)

    return app


if __name__ == "__main__":
    create_app().run(port=int(os.environ.get("PORT", 5000)))
