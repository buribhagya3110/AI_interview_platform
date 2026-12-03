"""
routes/interview_routes.py
--------------------------
All interview-related endpoints:

  GET  /interview/new           — domain/difficulty selection form
  POST /interview/start         — create a new interview session in DB
  GET  /interview/<id>          — the live interview room
  POST /interview/<id>/answer   — submit one answer (AJAX) → Gemini evaluation
  POST /interview/<id>/complete — mark session complete, compute averages
  GET  /interview/<id>/results  — show results page
  GET  /interview/history       — list past interviews
  GET  /interview/<id>/report   — generate + download PDF
"""

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, jsonify, send_file
)
from datetime import datetime
from bson import ObjectId
from database import get_db
from modules.gemini_module import generate_questions, evaluate_answer
from modules.pdf_module import generate_pdf
from routes.auth_routes import login_required
from config import ActiveConfig
import os

interview_bp = Blueprint("interview", __name__, url_prefix="/interview")


# ── NEW INTERVIEW SETUP ───────────────────────────────────────────────────

@interview_bp.route("/new", methods=["GET"])
@login_required
def new_interview():
    return render_template(
        "interview_setup.html",
        domains=ActiveConfig.DOMAINS,
        difficulties=ActiveConfig.DIFFICULTIES,
    )


# ── START INTERVIEW ───────────────────────────────────────────────────────

@interview_bp.route("/start", methods=["POST"])
@login_required
def start_interview():
    domain     = request.form.get("domain", "")
    difficulty = request.form.get("difficulty", "")

    if domain not in ActiveConfig.DOMAINS or difficulty not in ActiveConfig.DIFFICULTIES:
        flash("Invalid domain or difficulty selected.", "error")
        return redirect(url_for("interview.new_interview"))

    try:
        questions = generate_questions(domain, difficulty)
    except RuntimeError as exc:
        flash(f"Could not generate questions: {exc}", "error")
        return redirect(url_for("interview.new_interview"))

    db = get_db()
    doc = {
        "user_id":    session["user_id"],
        "domain":     domain,
        "difficulty": difficulty,
        "status":     "in_progress",
        "created_at": datetime.utcnow(),
        "completed_at": None,
        "questions":  questions,
        "session_scores": {},
    }
    result = db.interviews.insert_one(doc)
    interview_id = str(result.inserted_id)

    return redirect(url_for("interview.interview_room", interview_id=interview_id))


# ── INTERVIEW ROOM ────────────────────────────────────────────────────────

@interview_bp.route("/<interview_id>", methods=["GET"])
@login_required
def interview_room(interview_id):
    db        = get_db()
    interview = db.interviews.find_one({
        "_id":     ObjectId(interview_id),
        "user_id": session["user_id"],
    })

    if not interview:
        flash("Interview not found.", "error")
        return redirect(url_for("main.dashboard"))

    if interview["status"] == "completed":
        return redirect(url_for("interview.results", interview_id=interview_id))

    return render_template("interview_room.html", interview=interview,
                           interview_id=interview_id)


# ── SUBMIT ANSWER (AJAX) ──────────────────────────────────────────────────

@interview_bp.route("/<interview_id>/answer", methods=["POST"])
@login_required
def submit_answer(interview_id):
    """
    Receives JSON: { question_id, answer, answer_type }
    Returns  JSON: { success, evaluation }
    """
    data        = request.get_json(force=True)
    question_id = int(data.get("question_id", 1))
    answer      = data.get("answer", "").strip()
    answer_type = data.get("answer_type", "typed")

    db        = get_db()
    interview = db.interviews.find_one({
        "_id":     ObjectId(interview_id),
        "user_id": session["user_id"],
    })

    if not interview:
        return jsonify({"success": False, "error": "Interview not found"}), 404

    # Find the question
    question_text = ""
    for q in interview["questions"]:
        if q["question_id"] == question_id:
            question_text = q["question_text"]
            break

    if not question_text:
        return jsonify({"success": False, "error": "Question not found"}), 400

    # Evaluate with Gemini
    try:
        evaluation = evaluate_answer(
            domain=interview["domain"],
            difficulty=interview["difficulty"],
            question=question_text,
            answer=answer if answer else "I don't know",
            answer_type=answer_type,
        )
    except RuntimeError as exc:
        return jsonify({"success": False, "error": str(exc)}), 500

    # Persist answer + evaluation
    db.interviews.update_one(
        {
            "_id":                  ObjectId(interview_id),
            "questions.question_id": question_id,
        },
        {
            "$set": {
                "questions.$.user_answer": answer,
                "questions.$.answer_type": answer_type,
                "questions.$.evaluation":  evaluation,
            }
        }
    )

    return jsonify({"success": True, "evaluation": evaluation})


# ── COMPLETE INTERVIEW ────────────────────────────────────────────────────

@interview_bp.route("/<interview_id>/complete", methods=["POST"])
@login_required
def complete_interview(interview_id):
    db        = get_db()
    interview = db.interviews.find_one({
        "_id":     ObjectId(interview_id),
        "user_id": session["user_id"],
    })

    if not interview:
        return jsonify({"success": False, "error": "Not found"}), 404

    # Compute session averages from evaluated questions
    questions = interview.get("questions", [])
    evaluated = [q for q in questions if q.get("evaluation")]

    if evaluated:
        n = len(evaluated)
        avg_technical     = sum(q["evaluation"]["technical_score"]     for q in evaluated) / n
        avg_communication = sum(q["evaluation"]["communication_score"] for q in evaluated) / n
        avg_confidence    = sum(q["evaluation"]["confidence_score"]    for q in evaluated) / n
        avg_overall       = sum(q["evaluation"]["overall_score"]       for q in evaluated) / n
    else:
        avg_technical = avg_communication = avg_confidence = avg_overall = 0

    session_scores = {
        "avg_technical":     round(avg_technical,     1),
        "avg_communication": round(avg_communication, 1),
        "avg_confidence":    round(avg_confidence,    1),
        "avg_overall":       round(avg_overall,       1),
    }

    db.interviews.update_one(
        {"_id": ObjectId(interview_id)},
        {
            "$set": {
                "status":        "completed",
                "completed_at":  datetime.utcnow(),
                "session_scores": session_scores,
            }
        }
    )

    # Update user aggregate stats
    all_scores = list(db.interviews.find(
        {"user_id": session["user_id"], "status": "completed"},
        {"session_scores": 1}
    ))
    total = len(all_scores)
    if total:
        global_avg = sum(s.get("session_scores", {}).get("avg_overall", 0) for s in all_scores) / total
    else:
        global_avg = 0

    db.users.update_one(
        {"_id": ObjectId(session["user_id"])},
        {
            "$set": {
                "total_interviews": total,
                "avg_score":        round(global_avg, 1),
            }
        }
    )

    return jsonify({"success": True, "session_scores": session_scores})


# ── RESULTS ───────────────────────────────────────────────────────────────

@interview_bp.route("/<interview_id>/results", methods=["GET"])
@login_required
def results(interview_id):
    db        = get_db()
    interview = db.interviews.find_one({
        "_id":     ObjectId(interview_id),
        "user_id": session["user_id"],
    })

    if not interview:
        flash("Interview not found.", "error")
        return redirect(url_for("main.dashboard"))

    interview["_id"] = str(interview["_id"])
    return render_template("results.html", interview=interview,
                           interview_id=interview_id)


# ── HISTORY ───────────────────────────────────────────────────────────────

@interview_bp.route("/history", methods=["GET"])
@login_required
def history():
    db = get_db()
    interviews = list(
        db.interviews.find(
            {"user_id": session["user_id"], "status": "completed"},
            {"domain": 1, "difficulty": 1, "created_at": 1,
             "session_scores": 1, "questions": 0}
        ).sort("created_at", -1)
    )
    for iv in interviews:
        iv["_id"] = str(iv["_id"])

    return render_template("history.html", interviews=interviews)


# ── DOWNLOAD PDF REPORT ───────────────────────────────────────────────────

@interview_bp.route("/<interview_id>/report", methods=["GET"])
@login_required
def download_report(interview_id):
    db        = get_db()
    interview = db.interviews.find_one({
        "_id":     ObjectId(interview_id),
        "user_id": session["user_id"],
        "status":  "completed",
    })

    if not interview:
        flash("Completed interview not found.", "error")
        return redirect(url_for("interview.history"))

    user = db.users.find_one({"_id": ObjectId(session["user_id"])})

    # Check if PDF already exists
    existing = db.reports.find_one({"interview_id": interview_id})
    if existing and os.path.exists(existing["pdf_path"]):
        pdf_path = existing["pdf_path"]
    else:
        # Generate fresh PDF
        try:
            pdf_path = generate_pdf(interview, user)
        except Exception as exc:
            flash(f"PDF generation failed: {exc}", "error")
            return redirect(url_for("interview.results", interview_id=interview_id))

        # Save report record
        db.reports.insert_one({
            "user_id":      session["user_id"],
            "interview_id": interview_id,
            "pdf_path":     pdf_path,
            "created_at":   datetime.utcnow(),
        })

    filename = f"interview_report_{interview_id[:8]}.pdf"
    return send_file(pdf_path, as_attachment=True, download_name=filename,
                     mimetype="application/pdf")
