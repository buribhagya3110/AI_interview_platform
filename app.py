"""
app.py
------
Flask application entry point for the AI Interview Platform.

Architecture:
  - Creates the Flask app with config from config.py
  - Registers blueprints (auth, interview, main)
  - Initialises Flask-Session (filesystem sessions)
  - Verifies MongoDB connection on startup
  - Creates database indexes
  - Runs the dev server

Run:  python app.py
"""

import os
from flask import Flask, render_template
from flask_session import Session
from config import ActiveConfig
from database import test_connection, create_indexes
import os
from dotenv import load_dotenv

load_dotenv()

print(os.getenv("GEMINI_API_KEY"))
# ── Application factory ───────────────────────────────────────────────────

def create_app():
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    # Load config
    app.config.from_object(ActiveConfig)

    # Ensure reports directory exists
    os.makedirs(ActiveConfig.REPORTS_DIR, exist_ok=True)

    # Ensure session filesystem dir exists
    os.makedirs("flask_sessions", exist_ok=True)
    app.config["SESSION_FILE_DIR"] = "flask_sessions"

    # Initialise server-side sessions
    Session(app)

    # ── Register blueprints ───────────────────────────────────────────────
    from routes.auth_routes      import auth_bp
    from routes.interview_routes import interview_bp
    from routes.main_routes      import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(interview_bp)
    app.register_blueprint(main_bp)

    # ── Error handlers ────────────────────────────────────────────────────

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html",
                               code=404,
                               message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html",
                               code=500,
                               message="Internal server error. Please try again."), 500

    # ── Context processors ────────────────────────────────────────────────
    from flask import session as flask_session

    @app.context_processor
    def inject_user():
        """Make 'current_user' available in every template."""
        return {
            "current_user": {
                "logged_in":  "user_id" in flask_session,
                "username":   flask_session.get("username", ""),
                "full_name":  flask_session.get("full_name", ""),
                "user_id":    flask_session.get("user_id", ""),
            }
        }

    return app


# ── Entry point ───────────────────────────────────────────────────────────

app = create_app()

if __name__ == "__main__":
    print("=" * 60)
    print("  AI Interview Platform")
    print("=" * 60)

    # Test DB
    if test_connection():
        print("  [DB] MongoDB connected ✓")
        create_indexes()
    else:
        print("  [DB] WARNING: MongoDB not reachable.")
        print("       Start MongoDB or update MONGO_URI in .env")
    
    if not ActiveConfig.GEMINI_API_KEY:
        print("  [AI] WARNING: GEMINI_API_KEY not set in .env")
    else:
        print("  [AI] Gemini API key loaded ✓")

    print("  [WEB] Starting Flask on http://127.0.0.1:5000")
    print("=" * 60)

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=ActiveConfig.FLASK_ENV == "development",
    )
