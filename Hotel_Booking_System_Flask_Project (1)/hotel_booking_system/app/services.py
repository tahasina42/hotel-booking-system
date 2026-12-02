from datetime import date
from .db import get_db

class BookingError(ValueError):
    pass

def validate_dates(check_in, check_out, guests):
    try:
        start = date.fromisoformat(check_in)
        end = date.fromisoformat(check_out)
        guests = int(guests)
    except (TypeError, ValueError):
        raise BookingError("Enter valid dates and guest numbers.")
    if end <= start:
        raise BookingError("Check-out must be after check-in.")
    if start < date.today():
        raise BookingError("Check-in cannot be in the past.")
    if guests < 1:
        raise BookingError("At least one guest is required.")
    return (end - start).days, guests

def available_quantity(db, room_id, check_in, check_out):
    room = db.execute("SELECT quantity FROM rooms WHERE id = ? AND active = 1", (room_id,)).fetchone()
    if room is None:
        return 0
    row = db.execute("""
        SELECT COUNT(*) AS booked
        FROM bookings
        WHERE room_id = ?
          AND status IN ('pending','confirmed')
          AND check_in < ?
          AND check_out > ?
    """, (room_id, check_out, check_in)).fetchone()
    return max(0, room["quantity"] - row["booked"])

def create_booking(user_id, room_id, check_in, check_out, guests):
    days, guests = validate_dates(check_in, check_out, guests)
    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        room = db.execute("""
            SELECT r.*, h.name AS hotel_name, h.city
            FROM rooms r JOIN hotels h ON h.id = r.hotel_id
            WHERE r.id = ? AND r.active = 1 AND h.active = 1
        """, (room_id,)).fetchone()
        if room is None:
            raise BookingError("This room is no longer available.")
        if guests > room["capacity"]:
            raise BookingError("The number of guests exceeds this room's capacity.")
        available = available_quantity(db, room_id, check_in, check_out)
        if available < 1:
            raise BookingError("Sorry, this room is fully booked for those dates.")
        total = round(float(room["price_per_night"]) * days, 2)
        import secrets
        reference = "HB-" + secrets.token_hex(4).upper()
        db.execute("""
            INSERT INTO bookings(reference,user_id,room_id,check_in,check_out,guests,total_price,status,payment_status)
            VALUES(?,?,?,?,?,?,?,'confirmed','simulated')
        """, (reference, user_id, room_id, check_in, check_out, guests, total))
        db.commit()
        return reference
    except Exception:
        db.rollback()
        raise

def search_rooms(city, check_in, check_out, guests):
    days, guests = validate_dates(check_in, check_out, guests)
    db = get_db()
    rows = db.execute("""
        SELECT r.*, h.name AS hotel_name, h.city, h.address, h.description AS hotel_description,
               h.image_url,
               (SELECT COUNT(*) FROM bookings b
                WHERE b.room_id = r.id
                  AND b.status IN ('pending','confirmed')
                  AND b.check_in < ?
                  AND b.check_out > ?) AS booked
        FROM rooms r JOIN hotels h ON h.id = r.hotel_id
        WHERE r.active = 1 AND h.active = 1 AND r.capacity >= ?
          AND (? = '' OR h.city LIKE ? OR h.name LIKE ?)
        ORDER BY r.price_per_night ASC
    """, (check_out, check_in, guests, city, f"%{city}%", f"%{city}%")).fetchall()
    return [dict(row) for row in rows if row["quantity"] - row["booked"] > 0], days
