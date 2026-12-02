from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from .db import get_db
from .security import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.get("/")
@admin_required
def dashboard():
    db = get_db()
    stats = {
        "hotels": db.execute("SELECT COUNT(*) FROM hotels WHERE active=1").fetchone()[0],
        "rooms": db.execute("SELECT COUNT(*) FROM rooms WHERE active=1").fetchone()[0],
        "bookings": db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "customers": db.execute("SELECT COUNT(*) FROM users WHERE role='customer'").fetchone()[0],
    }
    bookings = db.execute("""
        SELECT b.*, u.name AS customer_name, u.email, r.room_type, h.name AS hotel_name
        FROM bookings b JOIN users u ON u.id=b.user_id
        JOIN rooms r ON r.id=b.room_id JOIN hotels h ON h.id=r.hotel_id
        ORDER BY b.created_at DESC LIMIT 20
    """).fetchall()
    return render_template("admin/dashboard.html", stats=stats, bookings=bookings)

@admin_bp.route("/hotels", methods=("GET","POST"))
@admin_required
def hotels():
    db = get_db()
    if request.method == "POST":
        name=request.form.get("name","").strip()
        city=request.form.get("city","").strip()
        address=request.form.get("address","").strip()
        description=request.form.get("description","").strip()
        image_url=request.form.get("image_url","").strip()
        if not all([name,city,address,description]):
            flash("Please complete all required hotel fields.","danger")
        else:
            db.execute("INSERT INTO hotels(name,city,address,description,image_url) VALUES(?,?,?,?,?)",
                       (name,city,address,description,image_url))
            db.commit()
            flash("Hotel added.","success")
        return redirect(url_for("admin.hotels"))
    rows=db.execute("SELECT * FROM hotels ORDER BY name").fetchall()
    return render_template("admin/hotels.html", hotels=rows)

@admin_bp.post("/hotel/<int:hotel_id>/toggle")
@admin_required
def toggle_hotel(hotel_id):
    db=get_db()
    row=db.execute("SELECT active FROM hotels WHERE id=?",(hotel_id,)).fetchone()
    if row is None: abort(404)
    db.execute("UPDATE hotels SET active=? WHERE id=?",(0 if row["active"] else 1,hotel_id))
    db.commit()
    flash("Hotel listing status updated.","success")
    return redirect(url_for("admin.hotels"))

@admin_bp.route("/rooms", methods=("GET","POST"))
@admin_required
def rooms():
    db=get_db()
    if request.method=="POST":
        try:
            hotel_id=int(request.form.get("hotel_id",""))
            capacity=int(request.form.get("capacity",""))
            quantity=int(request.form.get("quantity",""))
            price=float(request.form.get("price",""))
            room_type=request.form.get("room_type","").strip()
            description=request.form.get("description","").strip()
            if not room_type or not description or capacity<1 or quantity<1 or price<0:
                raise ValueError()
            db.execute("""INSERT INTO rooms(hotel_id,room_type,description,capacity,price_per_night,quantity)
                          VALUES(?,?,?,?,?,?)""",
                       (hotel_id,room_type,description,capacity,price,quantity))
            db.commit()
            flash("Room added.","success")
        except (ValueError, TypeError):
            flash("Enter valid room information.","danger")
        return redirect(url_for("admin.rooms"))
    hotels=db.execute("SELECT id,name FROM hotels ORDER BY name").fetchall()
    rows=db.execute("""SELECT r.*,h.name AS hotel_name FROM rooms r JOIN hotels h ON h.id=r.hotel_id
                       ORDER BY h.name,r.room_type""").fetchall()
    return render_template("admin/rooms.html", hotels=hotels, rooms=rows)

@admin_bp.post("/room/<int:room_id>/toggle")
@admin_required
def toggle_room(room_id):
    db=get_db()
    row=db.execute("SELECT active FROM rooms WHERE id=?",(room_id,)).fetchone()
    if row is None: abort(404)
    db.execute("UPDATE rooms SET active=? WHERE id=?",(0 if row["active"] else 1,room_id))
    db.commit()
    flash("Room listing status updated.","success")
    return redirect(url_for("admin.rooms"))

@admin_bp.post("/booking/<int:booking_id>/status")
@admin_required
def update_booking(booking_id):
    status=request.form.get("status","")
    if status not in ("pending","confirmed","cancelled","completed"):
        abort(400)
    db=get_db()
    cur=db.execute("UPDATE bookings SET status=? WHERE id=?",(status,booking_id))
    if cur.rowcount == 0: abort(404)
    db.commit()
    flash("Booking status updated.","success")
    return redirect(url_for("admin.dashboard"))
