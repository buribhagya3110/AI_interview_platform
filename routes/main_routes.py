"""
routes/main_routes.py
---------------------
Public pages and the main authenticated dashboard.

  GET /          — landing page
  GET /dashboard — authenticated dashboard with stats and charts
"""

from flask import Blueprint, render_template, redirect, url_for, session
from datetime import datetime, timedelta
from bson import ObjectId
from database import get_db
from routes.auth_routes import login_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Landing page — redirect to dashboard if already logged in."""
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    db   = get_db()
    user = db.users.find_one({"_id": ObjectId(session["user_id"])})

    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    # ── Stats ─────────────────────────────────────────────────────────────
    all_interviews = list(db.interviews.find(
        {"user_id": session["user_id"], "status": "completed"},
        {"domain": 1, "difficulty": 1, "session_scores": 1, "created_at": 1}
    ).sort("created_at", -1))

    total = len(all_interviews)

    # Average overall score
    avg_score = 0.0
    if total:
        avg_score = sum(
            iv.get("session_scores", {}).get("avg_overall", 0)
            for iv in all_interviews
        ) / total

    # Best score
    best_score = max(
        (iv.get("session_scores", {}).get("avg_overall", 0) for iv in all_interviews),
        default=0
    )

    # Domain breakdown (last 20 interviews)
    domain_counts = {}
    for iv in all_interviews[:20]:
        d = iv.get("domain", "Other")
        domain_counts[d] = domain_counts.get(d, 0) + 1

    # Recent 5
    recent = []
    for iv in all_interviews[:5]:
        iv["_id"] = str(iv["_id"])
        recent.append(iv)

    # Trend data — last 10 scores for chart
    trend_labels = []
    trend_scores = []
    for iv in reversed(all_interviews[-10:]):
        dt = iv.get("created_at", datetime.utcnow())
        trend_labels.append(dt.strftime("%d %b"))
        trend_scores.append(iv.get("session_scores", {}).get("avg_overall", 0))

    # Interviews this week
    one_week_ago = datetime.utcnow() - timedelta(days=7)
    this_week = sum(
        1 for iv in all_interviews
        if iv.get("created_at", datetime.min) >= one_week_ago
    )

    context = {
        "user":          user,
        "total":         total,
        "avg_score":     round(avg_score, 1),
        "best_score":    round(best_score, 1),
        "this_week":     this_week,
        "recent":        recent,
        "domain_counts": domain_counts,
        "trend_labels":  trend_labels,
        "trend_scores":  trend_scores,
    }

    return render_template("dashboard.html", **context)
