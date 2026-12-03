"""
database.py
-----------
MongoDB connection manager for the AI Interview Platform.

Provides:
  - get_db()        → returns the pymongo Database object
  - Collections:    db.users, db.interviews, db.reports (accessed via get_db())
  - create_indexes  → called once at app startup for performance

Architecture note: we use a module-level client so the TCP connection
pool is reused across all requests (pymongo is thread-safe).
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from config import ActiveConfig
import sys


# ── Module-level client (connection pool) ──────────────────────────────────
_client: MongoClient | None = None


def get_client() -> MongoClient:
    """Return (or lazily create) the singleton MongoClient."""
    global _client
    if _client is None:
        _client = MongoClient(
            ActiveConfig.MONGO_URI,
            serverSelectionTimeoutMS=5000,   # fail fast if MongoDB is down
        )
    return _client


def get_db():
    """Return the application's pymongo Database object."""
    return get_client()[ActiveConfig.MONGO_DB_NAME]


def test_connection() -> bool:
    """Ping MongoDB and return True/False. Called at startup."""
    try:
        get_client().admin.command("ping")
        return True
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        print(f"[DB] MongoDB connection failed: {exc}", file=sys.stderr)
        return False


def create_indexes():
    """
    Create MongoDB indexes for performance.
    Idempotent — safe to call on every startup.
    """
    db = get_db()

    # users collection
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.users.create_index([("username", ASCENDING)], unique=True)

    # interviews collection
    db.interviews.create_index([("user_id", ASCENDING)])
    db.interviews.create_index([("created_at", DESCENDING)])
    db.interviews.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

    # reports collection
    db.reports.create_index([("interview_id", ASCENDING)])
    db.reports.create_index([("user_id", ASCENDING)])

    print("[DB] Indexes ensured.")


# ── MongoDB Schema documentation (enforced in code, not hard constraints) ──

"""
COLLECTION: users
{
    "_id":          ObjectId,
    "username":     str  (unique),
    "email":        str  (unique),
    "password":     str  (bcrypt hash),
    "full_name":    str,
    "created_at":   datetime,
    "last_login":   datetime | None,
    "total_interviews": int,
    "avg_score":    float
}

COLLECTION: interviews
{
    "_id":          ObjectId,
    "user_id":      str  (ObjectId as string),
    "domain":       str,
    "difficulty":   str,
    "status":       "in_progress" | "completed",
    "created_at":   datetime,
    "completed_at": datetime | None,
    "questions": [
        {
            "question_id":   int,
            "question_text": str,
            "user_answer":   str,
            "answer_type":   "typed" | "voice",
            "evaluation": {
                "technical_score":     int  (0-100),
                "communication_score": int  (0-100),
                "confidence_score":    int  (0-100),
                "overall_score":       int  (0-100),
                "feedback":            str,
                "strengths":           [str],
                "improvements":        [str],
                "ideal_answer_hints":  str
            }
        }
    ],
    "session_scores": {
        "avg_technical":     float,
        "avg_communication": float,
        "avg_confidence":    float,
        "avg_overall":       float,
    }
}

COLLECTION: reports
{
    "_id":          ObjectId,
    "user_id":      str,
    "interview_id": str,
    "pdf_path":     str,
    "created_at":   datetime
}
"""
