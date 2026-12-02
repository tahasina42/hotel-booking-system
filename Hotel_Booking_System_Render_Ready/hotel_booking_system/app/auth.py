import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from .db import get_db

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        error = None
        if not name or not email or not password:
            error = "All fields are required."
        elif len(password) < 8:
            error = "Password must contain at least 8 characters."
        elif password != confirm:
            error = "Passwords do not match."
        if error:
            flash(error, "danger")
            return render_template("auth/register.html")
        db = get_db()
        try:
            cursor = db.execute(
                "INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'customer') RETURNING id",
                (name, email, generate_password_hash(password))
            )
            db.commit()
        except Exception as exc:
            if not isinstance(exc, sqlite3.IntegrityError) and exc.__class__.__name__ != "UniqueViolation":
                raise
            flash("An account with that email already exists.", "danger")
            return render_template("auth/register.html")
        session.clear()
        session["user_id"] = cursor.fetchone()["id"]
        session["name"] = name
        session["role"] = "customer"
        flash("Your account has been created. You can now book a room.", "success")
        return redirect(url_for("customer.index"))
    return render_template("auth/register.html")

@auth_bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Incorrect email or password.", "danger")
            return render_template("auth/login.html")
        session.clear()
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]
        flash(f"Welcome back, {user['name']}!", "success")
        if user["role"] == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("customer.index"))
    return render_template("auth/login.html")

@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("customer.index"))
