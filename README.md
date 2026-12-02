# Food Verse AI – Multimodal AI-Powered Food Intelligence Platform

Food Verse AI is a full-stack academic platform that combines computer vision, video frame analysis, audio processing, and multimodal large language model reasoning (Google Gemini) to analyze food, nutrition, freshness, kitchen hygiene, recipes, and personalized meal plans.

> **Current Implementation Status:** Epic 1 (Environment Setup) and **Activity 2.1 (Module 1: Food Recognition and Classification)** backend are implemented. Subsequent modules will be added incrementally.

---

## Current Architecture (Backend Foundation + Module 1)

```text
Food-Verse-AI/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── backend/
    ├── pytest.ini
    ├── requirements.txt
    ├── app/
    │   ├── main.py                      # FastAPI entrypoint, CORS, lifespan DB init
    │   ├── core/
    │   │   ├── config.py                # Pydantic Settings loaded from .env
    │   │   └── database.py              # Async SQLAlchemy + SQLite setup
    │   ├── models/
    │   │   └── history.py               # AnalysisHistory SQLite ORM model
    │   ├── schemas/
    │   │   └── food_recognition.py      # Request/response & Gemini structured schemas
    │   ├── routes/
    │   │   ├── health.py                # GET /api/health
    │   │   └── food_recognition.py      # POST /api/food-recognition/analyze, GET /recent
    │   └── services/
    │       ├── image_utils.py           # Pillow image validation & RGB normalization
    │       ├── gemini_service.py        # google-genai multimodal wrapper & error mapping
    │       └── food_recognition.py      # Module 1 orchestration & DB logging
    └── tests/
        └── test_food_recognition.py     # Pytest suite for Module 1
```

---

## Backend Setup & Configuration

### 1. Activate the Virtual Environment

From the project root (`Food-Verse-AI/`):

```powershell
.\backend\.venv\Scripts\Activate.ps1
```

*(If creating a fresh environment from scratch:)*

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` in the project root (or inside `backend/.env`):

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set your real API key (never commit `.env` to Git):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
MAX_IMAGE_SIZE_MB=10
```

> If `GEMINI_API_KEY` is missing or left as a placeholder, the backend will return HTTP `503` with a clear configuration message rather than generating fake results.

---

## Running the Backend Server

From the `backend/` directory (with `backend\.venv` activated):

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive Swagger documentation is available at:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **Health Check:** `GET http://127.0.0.1:8000/api/health`

---

## Module 1 API Endpoints (Activity 2.1)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health and integration readiness flags (never exposes secrets). |
| `POST` | `/api/food-recognition/analyze` | Multipart form upload (`file`: JPEG/PNG/WEBP/BMP/GIF, optional `notes`) returning structured dish and item identification with confidence scores. |
| `GET` | `/api/food-recognition/recent` | Lists recent food recognition analyses persisted in SQLite (`backend/data/food_verse.db`). |

---

## Running Backend Tests

From the `backend/` directory (with `backend\.venv` activated):

```powershell
pytest -v
```
