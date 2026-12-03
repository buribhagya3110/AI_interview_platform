# AI Interview Platform 🎯

A full-stack AI-powered mock interview platform built with Flask, MongoDB, and Google Gemini.

## Quick Start (Windows — VS Code)

### Step 1 — Install Prerequisites
- Python 3.10+: https://python.org/downloads
- MongoDB Community: https://www.mongodb.com/try/download/community
- Start MongoDB service: `net start MongoDB`

### Step 2 — Project Setup
```bash
cd ai_interview_platform
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3 — Configure .env
Edit the `.env` file:
```
SECRET_KEY=any-long-random-string-here
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=ai_interview_platform
GEMINI_API_KEY=your-key-from-aistudio.google.com
```

Get a free Gemini API key at: https://aistudio.google.com/

### Step 4 — Run
```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Folder Structure
```
ai_interview_platform/
├── app.py                  # Flask entry point
├── config.py               # Configuration (loads .env)
├── database.py             # MongoDB connection & schema docs
├── requirements.txt
├── .env                    # Your secrets (never commit this)
├── modules/
│   ├── gemini_module.py    # Gemini AI: question gen + evaluation
│   └── pdf_module.py       # PDF report generation
├── routes/
│   ├── auth_routes.py      # Register / Login / Logout / Profile
│   ├── interview_routes.py # Interview flow + history + download
│   └── main_routes.py      # Landing page + Dashboard
├── static/
│   ├── css/
│   │   ├── main.css        # Global design system (dark + glass)
│   │   ├── auth.css        # Login/Register page styles
│   │   ├── interview.css   # Interview room styles
│   │   └── dashboard.css   # Dashboard + results styles
│   └── js/
│       ├── main.js         # Global JS, toasts, loading overlay
│       ├── interview.js    # Voice/text, STT, TTS, AJAX evaluation
│       └── dashboard.js    # Chart.js charts
└── templates/
    ├── base.html           # Base layout (navbar, flash messages)
    ├── index.html          # Landing page
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── interview_setup.html
    ├── interview_room.html
    ├── results.html
    ├── history.html
    ├── profile.html
    └── error.html
```
