import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'customer' CHECK(role IN ('customer','admin')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS hotels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    address TEXT NOT NULL,
    description TEXT NOT NULL,
    image_url TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hotel_id INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    room_type TEXT NOT NULL,
    description TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK(capacity > 0),
    price_per_night REAL NOT NULL CHECK(price_per_night >= 0),
    quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity > 0),
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id),
    room_id INTEGER NOT NULL REFERENCES rooms(id),
    check_in TEXT NOT NULL,
    check_out TEXT NOT NULL,
    guests INTEGER NOT NULL CHECK(guests > 0),
    total_price REAL NOT NULL CHECK(total_price >= 0),
    status TEXT NOT NULL DEFAULT 'confirmed'
        CHECK(status IN ('pending','confirmed','cancelled','completed')),
    payment_status TEXT NOT NULL DEFAULT 'simulated'
        CHECK(payment_status IN ('simulated','unpaid','paid','refunded')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_rooms_hotel ON rooms(hotel_id);
CREATE INDEX IF NOT EXISTS idx_bookings_room_dates ON bookings(room_id, check_in, check_out, status);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id);
"""

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA busy_timeout = 5000")
    return g.db

def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()

def init_app(app):
    app.teardown_appcontext(close_db)

def seed_data():
    db = get_db()
    existing = db.execute("SELECT COUNT(*) AS n FROM hotels").fetchone()["n"]
    if existing == 0:
        hotels = [
            ("Ocean View Hotel", "Busan", "Haeundae Beach, Busan", "A relaxing coastal hotel close to Haeundae Beach, cafés and public transport.", "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=1200"),
            ("Seoul Central Stay", "Seoul", "Myeongdong, Seoul", "A convenient city hotel for shopping, restaurants and sightseeing in central Seoul.", "https://images.unsplash.com/photo-1564501049412-61c2a3083791?w=1200"),
            ("Jeju Garden Resort", "Jeju", "Seogwipo, Jeju", "A peaceful resort surrounded by gardens and beautiful island scenery.", "https://images.unsplash.com/photo-1571896349842-33c89424de2d?w=1200"),
        ]
        db.executemany(
            "INSERT INTO hotels(name,city,address,description,image_url) VALUES(?,?,?,?,?)",
            hotels
        )
        room_rows = [
            (1, "Standard Double", "Comfortable double room with private bathroom and Wi-Fi.", 2, 85000, 5),
            (1, "Family Ocean Room", "Spacious room with ocean views and space for a family.", 4, 145000, 3),
            (2, "City Twin Room", "Modern twin room close to city attractions.", 2, 92000, 6),
            (2, "Deluxe King", "Large king room with workspace and city view.", 2, 135000, 2),
            (3, "Garden Standard", "Quiet room overlooking the resort garden.", 2, 78000, 4),
            (3, "Family Suite", "Family suite with a separate seating area.", 5, 160000, 2),
        ]
        db.executemany(
            "INSERT INTO rooms(hotel_id,room_type,description,capacity,price_per_night,quantity) VALUES(?,?,?,?,?,?)",
            room_rows
        )
    admin = db.execute("SELECT id FROM users WHERE email = ?", ("admin@hotelbooking.local",)).fetchone()
    if not admin:
        db.execute(
            "INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
            ("System Administrator", "admin@hotelbooking.local", generate_password_hash("Admin123!"), "admin")
        )
    db.commit()
