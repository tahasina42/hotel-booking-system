from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from .db import get_db
from .services import search_rooms, create_booking, BookingError, available_quantity
from .security import login_required

customer_bp = Blueprint("customer", __name__)

@customer_bp.route("/")
def index():
    city = request.args.get("city", "").strip()
    check_in = request.args.get("check_in", "")
    check_out = request.args.get("check_out", "")
    guests = request.args.get("guests", "1")
    results = []
    searched = False
    error = None
    if city or check_in or check_out:
        searched = True
        try:
            results, days = search_rooms(city, check_in, check_out, guests)
        except BookingError as exc:
            error = str(exc)
    hotels = get_db().execute("""
        SELECT h.*, MIN(r.price_per_night) AS starting_price
        FROM hotels h LEFT JOIN rooms r ON r.hotel_id=h.id AND r.active=1
        WHERE h.active=1 GROUP BY h.id ORDER BY h.id DESC
    """).fetchall()
    return render_template("customer/index.html", hotels=hotels, results=results,
                           searched=searched, error=error, city=city,
                           check_in=check_in, check_out=check_out, guests=guests,
                           today=date.today().isoformat())

@customer_bp.route("/room/<int:room_id>")
def room_detail(room_id):
    room = get_db().execute("""
        SELECT r.*, h.name AS hotel_name, h.city, h.address, h.image_url,
               h.description AS hotel_description
        FROM rooms r JOIN hotels h ON h.id=r.hotel_id
        WHERE r.id=? AND r.active=1 AND h.active=1
    """, (room_id,)).fetchone()
    if room is None:
        abort(404)
    return render_template("customer/room.html", room=room, today=date.today().isoformat())

@customer_bp.post("/book/<int:room_id>")
@login_required
def book(room_id):
    try:
        reference = create_booking(
            session["user_id"], room_id,
            request.form.get("check_in", ""),
            request.form.get("check_out", ""),
            request.form.get("guests", "1")
        )
        flash(f"Booking confirmed. Your reference is {reference}. Payment is simulated for this prototype.", "success")
        return redirect(url_for("customer.my_bookings"))
    except BookingError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("customer.room_detail", room_id=room_id))

@customer_bp.get("/my-bookings")
@login_required
def my_bookings():
    bookings = get_db().execute("""
        SELECT b.*, r.room_type, h.name AS hotel_name, h.city
        FROM bookings b JOIN rooms r ON r.id=b.room_id
        JOIN hotels h ON h.id=r.hotel_id
        WHERE b.user_id=? ORDER BY b.created_at DESC
    """, (session["user_id"],)).fetchall()
    return render_template("customer/bookings.html", bookings=bookings)

@customer_bp.post("/booking/<int:booking_id>/cancel")
@login_required
def cancel_booking(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=? AND user_id=?",
                         (booking_id, session["user_id"])).fetchone()
    if booking is None:
        abort(404)
    if booking["status"] not in ("pending", "confirmed"):
        flash("This booking can no longer be cancelled.", "warning")
    else:
        db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        db.commit()
        flash("Your booking has been cancelled.", "success")
    return redirect(url_for("customer.my_bookings"))
