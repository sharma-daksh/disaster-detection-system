# Disaster Alert System — React + FastAPI

Complete replacement for `Dashboard.py` (Streamlit).
Same features, proper React frontend + FastAPI backend.

---

## Folder structure

```
disaster-alert/
│
├── backend/
│   ├── main.py                        ← FastAPI server  (NEW — replaces Dashboard.py)
│   ├── requirements.txt               ← Python dependencies
│   ├── .env.example                   ← Copy to .env and fill Twilio creds
│   │
│   ├── Distilbert.py                  ← Train disaster model  (unchanged)
│   ├── distilbert_fakerealtweets.py   ← Train fake/real model (unchanged)
│   ├── tweet_traffic_analyzer.py      ← Confidence engine     (unchanged)
│   ├── demo_traffic_analyzer.py       ← Demo script           (unchanged)
│   ├── testing.py                     ← Test disaster model   (unchanged)
│   ├── testing_fakenews.py            ← Test fake/real model  (unchanged)
│   │
│   ├── tweets.csv                     ← Kaggle disaster dataset
│   ├── train.csv                      ← Fake/real tweet dataset
│   └── yolov8n.pt                     ← YOLOv8 weights
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css
        ├── api.js
        ├── AuthContext.jsx
        ├── components/
        │   ├── Navbar.jsx
        │   ├── ConfidenceBar.jsx
        │   ├── DisasterMap.jsx
        │   └── RespondersPanel.jsx
        └── pages/
            ├── LoginPage.jsx
            ├── DetectPage.jsx
            ├── HistoryPage.jsx
            └── FakeNewsPage.jsx
```

---

## STEP 1 — Train your models (skip if already trained)

```bash
cd backend

# Train disaster classifier  →  saves to ./distilbert-disaster/
python Distilbert.py

# Train fake/real classifier →  saves to ./results_fakenews/
python distilbert_fakerealtweets.py
```

After training, your `backend/` folder should contain:
```
backend/
  distilbert-disaster/        ← created by Distilbert.py
  results_fakenews/           ← created by distilbert_fakerealtweets.py
```

---

## STEP 2 — Configure Twilio (optional — SMS won't send without it)

```bash
cd backend
cp .env.example .env
# Open .env and fill in your Twilio credentials
```

Or set environment variables directly in your terminal:

```bash
export TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxx
export TWILIO_AUTH_TOKEN=your_auth_token
export TWILIO_FROM_NUMBER=+1xxxxxxxxxx
export TWILIO_TO_NUMBER=+91xxxxxxxxxx
```

---

## STEP 3 — Start the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API is now live at: http://localhost:8000
Auto-generated API docs: http://localhost:8000/docs

---

## STEP 4 — Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

App opens at: **http://localhost:5173**

---

## API reference

| Method | Endpoint                    | What it does                               |
|--------|-----------------------------|--------------------------------------------|
| GET    | /health                     | Check model load status                    |
| POST   | /analyze/tweet              | Disaster detection + geocode + responders  |
| POST   | /analyze/image              | YOLOv8 image disaster detection            |
| POST   | /analyze/fakenews           | Single tweet fake / real classification    |
| POST   | /analyze/fakenews/batch     | Batch fake / real classification           |

---

## Feature mapping — Streamlit → React

| Streamlit feature            | Where it lives now                          |
|------------------------------|---------------------------------------------|
| Login + token counter        | `/login` page + `AuthContext.jsx` + Navbar  |
| Tweet input + analysis       | `DetectPage.jsx` (main form)                |
| Multilingual detection       | Sidebar toggle → sent to `/analyze/tweet`   |
| Disaster type / severity     | Returned by backend, shown as badges        |
| Geocoding + location         | `backend/main.py` → Nominatim API           |
| Interactive map              | `DisasterMap.jsx` (react-leaflet)           |
| Responders + NGOs            | `RespondersPanel.jsx` ← backend Overpass    |
| Twilio SMS alert             | Auto-triggered in `backend/main.py`         |
| Image upload + YOLO          | File drop zone in `DetectPage.jsx`          |
| Fake news — single tweet     | `/fakenews` page → Single tweet tab         |
| Fake news — batch            | `/fakenews` page → Batch tab                |
| Download CSV                 | Download button in Batch tab                |
| Detection history            | `/history` page (state in `App.jsx`)        |
| Claim reward tokens          | "Claim 10 tokens" button on disaster result |
| Language filter + type filter| Sidebar pills in `DetectPage.jsx`           |
