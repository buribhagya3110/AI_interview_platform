"""
routes/auth_routes.py
---------------------
Handles all authentication endpoints:
  GET/POST  /register  — new account creation
  GET/POST  /login     — authenticate existing user
  GET       /logout    — clear session
  GET       /profile   — view / edit profile (requires login)

Uses bcrypt for password hashing.
Stores user_id and username in the Flask session after login.
"""

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash, jsonify
)
import bcrypt
from datetime import datetime
from bson import ObjectId
from database import get_db

auth_bp = Blueprint("auth", __name__)


# ── Helper ────────────────────────────────────────────────────────────────

def login_required(f):
    """Decorator: redirect to /login if user is not authenticated."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


# ── REGISTER ─────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    # Already logged in → go to dashboard
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username  = request.form.get("username", "").strip().lower()
        email     = request.form.get("email", "").strip().lower()
        password  = request.form.get("password", "")
        confirm   = request.form.get("confirm_password", "")

        # ── Validation ──────────────────────────────────────────────────
        errors = []
        if not full_name:
            errors.append("Full name is required.")
        if len(username) < 3:
            errors.append("Username must be at least 3 characters.")
        if "@" not in email:
            errors.append("Enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("register.html",
                                   full_name=full_name, username=username, email=email)

        db = get_db()

        # Check uniqueness
        if db.users.find_one({"email": email}):
            flash("An account with that email already exists.", "error")
            return render_template("register.html", username=username)

        if db.users.find_one({"username": username}):
            flash("That username is already taken.", "error")
            return render_template("register.html", email=email)

        # Hash password
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

        user_doc = {
            "full_name":         full_name,
            "username":          username,
            "email":             email,
            "password":          hashed,
            "created_at":        datetime.utcnow(),
            "last_login":        None,
            "total_interviews":  0,
            "avg_score":         0.0,
        }

        result = db.users.insert_one(user_doc)

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


# ── LOGIN ─────────────────────────────────────────────────────────────────

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip().lower()
        password   = request.form.get("password", "")

        db   = get_db()
        user = db.users.find_one(
            {"$or": [{"email": identifier}, {"username": identifier}]}
        )

        if not user or not bcrypt.checkpw(password.encode("utf-8"), user["password"]):
            flash("Invalid credentials. Please try again.", "error")
            return render_template("login.html", identifier=identifier)

        # Start session
        session["user_id"]   = str(user["_id"])
        session["username"]  = user["username"]
        session["full_name"] = user.get("full_name", user["username"])

        # Update last_login
        db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"last_login": datetime.utcnow()}}
        )

        flash(f"Welcome back, {user.get('full_name', user['username'])}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


# ── LOGOUT ────────────────────────────────────────────────────────────────

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


# ── PROFILE ──────────────────────────────────────────────────────────────

@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db   = get_db()
    user = db.users.find_one({"_id": ObjectId(session["user_id"])})
    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        new_pw    = request.form.get("new_password", "")
        confirm   = request.form.get("confirm_password", "")

        updates = {}
        if full_name:
            updates["full_name"] = full_name
            session["full_name"] = full_name

        if new_pw:
            if len(new_pw) < 6:
                flash("New password must be at least 6 characters.", "error")
            elif new_pw != confirm:
                flash("Passwords do not match.", "error")
            else:
                updates["password"] = bcrypt.hashpw(new_pw.encode(), bcrypt.gensalt())
                flash("Password updated.", "success")

        if updates:
            db.users.update_one({"_id": user["_id"]}, {"$set": updates})
            flash("Profile updated.", "success")

        return redirect(url_for("auth.profile"))

    # Fetch interview stats
    interviews = list(db.interviews.find(
        {"user_id": session["user_id"], "status": "completed"},
        {"session_scores": 1, "domain": 1, "difficulty": 1, "created_at": 1}
    ).sort("created_at", -1).limit(5))

    return render_template("profile.html", user=user, recent=interviews)
