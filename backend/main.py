"""
Disaster Alert System — FastAPI Backend v3
- CLIP zero-shot image classification replaces YOLOv8
- /tweets/live endpoint streams random tweets from tweets.csv
- All other features unchanged
"""

import os, re, io, random
from datetime import datetime
from typing import Optional

import torch
import numpy as np
import requests
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    CLIPProcessor,
    CLIPModel,
)
from PIL import Image

from langdetect import detect, LangDetectException
from deep_translator import GoogleTranslator
import langcodes

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="Disaster Alert API", version="3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Device ────────────────────────────────────────────────────────────────────
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[INFO] Using device: {DEVICE}")

# ── DistilBERT models ─────────────────────────────────────────────────────────
def _load_distilbert(path: str):
    try:
        tok = DistilBertTokenizerFast.from_pretrained(path)
        mdl = DistilBertForSequenceClassification.from_pretrained(path).to(DEVICE)
        mdl.eval()
        print(f"[OK] Loaded DistilBERT from {path}")
        return mdl, tok
    except Exception as e:
        print(f"[WARN] Could not load DistilBERT at {path}: {e}")
        return None, None

disaster_model, disaster_tok = _load_distilbert("./distilbert-disaster")
fakenews_model, fakenews_tok = _load_distilbert("./results_fakenews")

# ── CLIP zero-shot image model ────────────────────────────────────────────────
clip_model     = None
clip_processor = None
try:
    print("[INFO] Loading CLIP for zero-shot image classification...")
    clip_model     = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(DEVICE)
    clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    clip_model.eval()
    print("[OK] CLIP zero-shot model loaded")
except Exception as e:
    print(f"[WARN] CLIP not loaded: {e}")

# Candidate labels for zero-shot disaster classification
CLIP_DISASTER_LABELS = [
    "a flood with water covering streets and buildings",
    "an earthquake with collapsed buildings and rubble",
    "a wildfire or forest fire with flames and smoke",
    "a severe storm with dark clouds and strong winds",
    "a landslide or mudslide covering roads",
    "a volcanic eruption with lava and ash",
    "a tsunami with large waves",
    "an industrial accident with fire and toxic smoke",
    "a normal safe everyday scene with no disaster",
    "a peaceful landscape with no damage",
]
CLIP_DISASTER_INDICES = list(range(8))   # first 8 are disaster labels
CLIP_SAFE_INDICES     = [8, 9]

# ── tweets.csv loader (for live feed) ─────────────────────────────────────────
_tweets_df = None
def _load_tweets_csv():
    global _tweets_df
    if _tweets_df is not None:
        return _tweets_df
    try:
        df = pd.read_csv("./tweets.csv")[["text", "target"]].dropna()
        df["text"] = df["text"].astype(str)
        _tweets_df = df
        print(f"[OK] Loaded {len(df)} tweets from tweets.csv")
        return df
    except Exception as e:
        print(f"[WARN] Could not load tweets.csv: {e}")
        return None

_load_tweets_csv()

# ── Disaster type detection ───────────────────────────────────────────────────
def get_disaster_type(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ['flood','flooded','flooding','tsunami','water','rain','storm','hurricane','cyclone','typhoon','downpour','overflow','river','coastal']):
        return 'Flood'
    if any(w in t for w in ['earthquake','quake','tremor','seismic','shaking','collapse','epicenter','magnitude','aftershock','fault']):
        return 'Earthquake'
    if any(w in t for w in ['fire','wildfire','blaze','burning','smoke','flame','arson','explosion','blast','bomb','ablaze']):
        return 'Fire'
    if any(w in t for w in ['storm','tornado','hurricane','cyclone','typhoon','thunder','lightning','wind','gale','blizzard','snow','ice','hail']):
        return 'Storm'
    if any(w in t for w in ['landslide','avalanche','mudslide','rockslide','sinkhole','mud','cliff','collapsing']):
        return 'Landslide'
    if any(w in t for w in ['drought','famine','hunger','starvation','water shortage','dry','arid']):
        return 'Drought'
    if any(w in t for w in ['volcano','volcanic','eruption','lava','ash','magma','crater']):
        return 'Volcanic'
    if any(w in t for w in ['industrial','factory','nuclear','radiation','gas leak']):
        return 'Industrial'
    if any(w in t for w in ['accident','crash','collision','train','plane','ship']):
        return 'Transport'
    return 'Other'

# ── Multilingual helpers ──────────────────────────────────────────────────────
MULTILINGUAL_KEYWORDS = {
    'hi': {
        'flood':      ['बाढ़','पानी','जलप्रलय','सुनामी','बारिश','तूफान','चक्रवात'],
        'earthquake': ['भूकंप','भूचाल','जमीन हिली'],
        'fire':       ['आग','अग्निकांड','विस्फोट'],
        'storm':      ['तूफान','आंधी','बिजली'],
        'landslide':  ['भूस्खलन','पहाड़ गिरा'],
    },
    'bn': {
        'flood':      ['বন্যা','পানি','সুনামি','ঝড়','ঘূর্ণিঝড়'],
        'earthquake': ['ভূমিকম্প','মাটি কাঁপছে'],
        'fire':       ['আগুন','অগ্নিকাণ্ড'],
        'storm':      ['ঝড়','বজ্রপাত','ঘূর্ণিঝড়'],
    },
    'ta': {'flood':['வெள்ளம்'],'earthquake':['நிலநடுக்கம்'],'fire':['தீ']},
    'te': {'flood':['వరద'],'earthquake':['భూకంపం'],'fire':['అగ్ని']},
    'mr': {'flood':['पूर'],'earthquake':['भूकंप'],'fire':['आग']},
    'gu': {'flood':['પૂર'],'earthquake':['ભૂકંપ'],'fire':['આગ']},
    'kn': {'flood':['ನೀರು'],'earthquake':['ಭೂಕಂಪ'],'fire':['ಅಗ್ನಿ']},
    'ml': {'flood':['വെള്ളപ്പൊക്കം'],'earthquake':['ഭൂകമ്പം'],'fire':['തീ']},
    'pa': {'flood':['ਹੜ੍ਹ'],'earthquake':['ਭੂਚਾਲ'],'fire':['ਅੱਗ']},
    'ur': {'flood':['سیلاب'],'earthquake':['زلزلہ'],'fire':['آگ']},
}

def detect_language(text: str) -> str:
    try:
        if not text or len(text.strip()) < 3:
            return 'unknown'
        return detect(text)
    except Exception:
        return 'unknown'

def translate_to_english(text: str):
    try:
        src = detect_language(text)
        if src in ('en', 'unknown'):
            return text, src
        translated = GoogleTranslator(source=src, target='en').translate(text)
        return translated, src
    except Exception:
        return text, 'unknown'

def get_language_name(code: str) -> str:
    try:
        return langcodes.Language.get(code).display_name()
    except Exception:
        return (code or 'unknown').upper()

def get_multilingual_disaster_type(text: str, lang: str) -> str:
    if lang == 'en':
        return get_disaster_type(text)
    if lang in MULTILINGUAL_KEYWORDS:
        tl = text.lower()
        for dtype, words in MULTILINGUAL_KEYWORDS[lang].items():
            if any(w in tl for w in words):
                return dtype.title()
    return get_disaster_type(text)

# ── Text prediction ───────────────────────────────────────────────────────────
def predict_text(text: str, model, tokenizer):
    if not model or not tokenizer:
        return None, 0.0
    try:
        inputs = tokenizer(text, truncation=True, padding=True, max_length=128, return_tensors="pt")
        inputs = {k: v.to(DEVICE) for k, v in inputs.items()}
        with torch.no_grad():
            out   = model(**inputs)
            probs = torch.softmax(out.logits, dim=-1)
            pred  = torch.argmax(out.logits, dim=-1).item()
            conf  = probs[0][pred].item()
        return pred, conf
    except Exception as e:
        print(f"[ERROR] predict_text: {e}")
        return None, 0.0

# ── Geocoding ─────────────────────────────────────────────────────────────────
KNOWN_CITIES = {
    'mumbai','delhi','bangalore','hyderabad','ahmedabad','chennai','kolkata','pune',
    'jaipur','surat','lucknow','kanpur','nagpur','indore','thane','bhopal','patna',
    'vadodara','ludhiana','agra','nashik','faridabad','meerut','rajkot','kalyan',
    'varanasi','srinagar','london','paris','berlin','madrid','rome','amsterdam',
    'new york','los angeles','chicago','houston','phoenix','san francisco','seattle',
    'boston','denver','atlanta','miami','tokyo','beijing','shanghai','hong kong',
    'singapore','seoul','bangkok','jakarta','manila','kuala lumpur','dubai',
    'istanbul','cairo','lagos','nairobi','johannesburg','sydney','melbourne','toronto',
    'vancouver','montreal','moscow','kyiv','warsaw','prague','budapest','athens',
}
INDIA_STATES = {
    'andhra pradesh','assam','bihar','chhattisgarh','goa','gujarat','haryana',
    'karnataka','kerala','madhya pradesh','maharashtra','manipur','meghalaya',
    'odisha','punjab','rajasthan','tamil nadu','telangana','uttar pradesh',
    'uttarakhand','west bengal','delhi','jammu','kashmir',
}
COUNTRIES = {
    'india','pakistan','bangladesh','nepal','sri lanka','myanmar','afghanistan',
    'iran','iraq','turkey','ukraine','russia','china','japan','south korea',
    'usa','uk','france','germany','italy','spain','brazil','mexico','canada',
    'australia','indonesia','philippines',
}
NON_PLACE_WORDS = {
    'the','and','or','but','for','with','from','that','this','will','been',
    'have','has','had','are','were','was','be','is','it','its','we','our',
    'they','their','he','she','you','your','said','says','told','reported',
    'people','area','region','city','town','village','monday','tuesday',
    'wednesday','thursday','friday','saturday','sunday','january','february',
    'march','april','may','june','july','august','september','october',
    'november','december',
}

def extract_place_candidates(text: str):
    candidates = []
    for m in re.finditer(r'\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})*)\b', text):
        phrase = m.group(1)
        if not all(w.lower() in NON_PLACE_WORDS for w in phrase.split()):
            candidates.append(phrase)
    for m in re.finditer(r'\b(?:in|at|from|near|around)\s+([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})*)', text):
        candidates.append(m.group(1))
    return list(dict.fromkeys(candidates))

def nominatim_lookup(query: str):
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1},
            headers={"User-Agent": "disaster-alert-app/3.0"},
            timeout=8,
        )
        if r.status_code == 200 and r.json():
            el = r.json()[0]
            return float(el['lat']), float(el['lon']), el.get('display_name', '')
    except Exception:
        pass
    return None, None, None

def is_plausible_place(name: str) -> bool:
    lower = name.lower()
    words = lower.split()
    if not words or len(lower) < 3:
        return False
    if all(w in NON_PLACE_WORDS for w in words):
        return False
    return True

def geocode_text(text: str):
    candidates = extract_place_candidates(text)
    best = (None, None, None, 0.0)
    for cand in candidates:
        if not is_plausible_place(cand):
            continue
        lat, lon, display = nominatim_lookup(cand)
        if lat is None:
            continue
        conf = 0.0
        cl = cand.lower()
        if cl in KNOWN_CITIES:   conf += 0.4
        elif cl in INDIA_STATES: conf += 0.3
        elif cl in COUNTRIES:    conf += 0.2
        if display:
            cw = set(re.findall(r'[a-zA-Z]+', cl))
            dw = set(re.findall(r'[a-zA-Z]+', display.lower()))
            if cw.issubset(dw): conf += 0.3
            elif len(cw & dw) >= len(cw) * 0.5: conf += 0.15
        if cl in text.lower(): conf += 0.2
        if len(cand) > 5: conf += 0.1
        conf = min(conf, 1.0)
        if conf > best[3]:
            best = (lat, lon, cand, conf)
            if conf > 0.9:
                break
    if best[3] < 0.4:
        tl = text.lower()
        for place in sorted(KNOWN_CITIES | INDIA_STATES | COUNTRIES, key=len, reverse=True):
            if place and place in tl:
                lat, lon, _ = nominatim_lookup(place)
                if lat:
                    best = (lat, lon, place, 0.3)
                    break
    return best[0], best[1], best[2]

# ── Responders & NGOs ─────────────────────────────────────────────────────────
def _overpass_query(lat, lon, key, val, radius=50000, limit=50):
    q = f"""[out:json][timeout:25];
(node(around:{radius},{lat},{lon})["{key}"="{val}"];
 way(around:{radius},{lat},{lon})["{key}"="{val}"];
 relation(around:{radius},{lat},{lon})["{key}"="{val}"];);out center;"""
    try:
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=30)
        if r.status_code != 200:
            return []
        out = []
        for el in r.json().get("elements", []):
            tags = el.get("tags", {}) or {}
            name = tags.get("name") or tags.get("operator")
            if el.get("type") in ("way", "relation"):
                lat_e = el.get("center", {}).get("lat")
                lon_e = el.get("center", {}).get("lon")
            else:
                lat_e = el.get("lat")
                lon_e = el.get("lon")
            if not name or not lat_e or not lon_e:
                continue
            phone   = next((tags.get(k) for k in ("phone","contact:phone","telephone") if tags.get(k)), None)
            email   = next((tags.get(k) for k in ("email","contact:email") if tags.get(k)), None)
            out.append({"name": name, "lat": float(lat_e), "lon": float(lon_e), "phone": phone, "email": email})
            if len(out) >= limit:
                break
        return out
    except Exception:
        return []

def _is_dental(tags, name):
    n = (name or "").lower()
    return bool(re.search(r"\b(dent|dental|dentist|orthodont|tooth)\b", n))

def _is_vet(tags):
    return (tags or {}).get("amenity") == "veterinary"

def fetch_responders(lat, lon):
    def pick(nodes, n=2):
        good = [x for x in nodes if not _is_dental({}, x.get("name","")) and not _is_vet({})]
        with_contact = [x for x in good if x.get("phone") or x.get("email")]
        result = with_contact[:n]
        if len(result) < n:
            result += [x for x in good if x not in result][:n - len(result)]
        return result[:n]
    hosp   = pick(_overpass_query(lat, lon, "amenity", "hospital") + _overpass_query(lat, lon, "amenity", "clinic"))
    police = pick(_overpass_query(lat, lon, "amenity", "police"))
    fire   = pick(_overpass_query(lat, lon, "amenity", "fire_station"))
    return {"hospitals": hosp, "police": police, "fire": fire}

def fetch_ngos(lat, lon, place=None, n=3):
    q = f"""[out:json][timeout:25];
(node(around:50000,{lat},{lon})["office"~"ngo|non_profit|charity",i];
 way(around:50000,{lat},{lon})["office"~"ngo|non_profit|charity",i];
 node(around:50000,{lat},{lon})["charity"];);out center;"""
    try:
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=30)
        ngos = []
        if r.status_code == 200:
            for el in r.json().get("elements", []):
                tags = el.get("tags", {}) or {}
                name = tags.get("name") or tags.get("operator")
                lat_e = el.get("lat"); lon_e = el.get("lon")
                if not name or not lat_e or not lon_e:
                    continue
                if _is_dental(tags, name) or _is_vet(tags):
                    continue
                phone   = next((tags.get(k) for k in ("phone","contact:phone") if tags.get(k)), None)
                email   = next((tags.get(k) for k in ("email","contact:email") if tags.get(k)), None)
                website = next((tags.get(k) for k in ("website","url") if tags.get(k)), None)
                ngos.append({"name": name, "lat": float(lat_e), "lon": float(lon_e),
                             "phone": phone, "email": email, "website": website})
        with_contact = [x for x in ngos if x.get("phone") or x.get("email")]
        return (with_contact or ngos)[:n]
    except Exception:
        return []

# ── Twilio ────────────────────────────────────────────────────────────────────
def send_sms(body: str):
    sid   = os.getenv("TWILIO_ACCOUNT_SID", "")
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    from_ = os.getenv("TWILIO_FROM_NUMBER", "")
    to    = os.getenv("TWILIO_TO_NUMBER", "")
    if not all([sid, token, from_, to]):
        return False, "Twilio env vars not set"
    try:
        from twilio.rest import Client
        Client(sid, token).messages.create(body=body, from_=from_, to=to)
        return True, "SMS sent"
    except Exception as e:
        return False, str(e)

# ══════════════════════════════════════════════════════════════════════════════
# API ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/health")
def health():
    return {
        "status":        "ok",
        "device":        DEVICE,
        "disaster_model": disaster_model is not None,
        "fakenews_model": fakenews_model is not None,
        "clip_model":     clip_model is not None,
    }


# ── Live tweets feed ──────────────────────────────────────────────────────────
@app.get("/tweets/live")
def live_tweets(count: int = 18):
    """Return random tweets from tweets.csv with disaster prediction applied."""
    df = _load_tweets_csv()
    if df is None:
        raise HTTPException(503, "tweets.csv not loaded")

    sample = df.sample(min(count * 3, len(df)))  # oversample, filter down
    results = []

    for _, row in sample.iterrows():
        text = str(row["text"])
        csv_label = int(row["target"])  # ground truth from CSV

        # Run through DistilBERT for confidence
        pred, conf = predict_text(text, disaster_model, disaster_tok)
        if pred is None:
            # fallback to CSV label
            pred = csv_label
            conf = 0.75

        # Language detection
        lang = detect_language(text)
        translated = text
        if lang not in ('en', 'unknown'):
            translated, _ = translate_to_english(text)

        is_disaster  = pred == 1
        severity     = "High" if conf >= 0.75 else "Low"
        disaster_type = get_multilingual_disaster_type(text, lang) if is_disaster else "Safe"

        results.append({
            "text":         text,
            "translated":   translated if translated != text else None,
            "lang":         lang,
            "lang_name":    get_language_name(lang),
            "is_disaster":  is_disaster,
            "confidence":   round(conf, 3),
            "severity":     severity,
            "type":         disaster_type,
            "timestamp":    datetime.now().isoformat(),
        })

        if len(results) >= count:
            break

    random.shuffle(results)
    return {"tweets": results}


# ── Tweet analysis ────────────────────────────────────────────────────────────
class TweetRequest(BaseModel):
    text: str
    multilingual: bool = True

@app.post("/analyze/tweet")
def analyze_tweet(req: TweetRequest):
    text = req.text.strip()
    if not text:
        raise HTTPException(400, "Empty text")

    detected_lang   = detect_language(text) if req.multilingual else 'en'
    translated_text = text
    if req.multilingual and detected_lang not in ('en', 'unknown'):
        translated_text, _ = translate_to_english(text)

    pred, conf = predict_text(translated_text, disaster_model, disaster_tok)
    if pred is None:
        raise HTTPException(503, "Disaster model not loaded")

    is_disaster   = pred == 1
    severity      = "High" if conf >= 0.8 else "Low"
    disaster_type = get_multilingual_disaster_type(text, detected_lang) if is_disaster else None

    result = {
        "is_disaster":     is_disaster,
        "confidence":      round(conf, 4),
        "severity":        severity,
        "disaster_type":   disaster_type,
        "detected_lang":   detected_lang,
        "lang_name":       get_language_name(detected_lang),
        "translated_text": translated_text if translated_text != text else None,
        "lat": None, "lon": None, "place": None,
        "responders": None, "ngos": None,
        "sms_sent": False, "sms_error": None,
        "timestamp": datetime.now().isoformat(),
    }

    if is_disaster:
        lat, lon, place = geocode_text(text)
        result.update({"lat": lat, "lon": lon, "place": place})
        if lat and lon:
            try:
                result["responders"] = fetch_responders(lat, lon)
            except Exception as e:
                print(f"[WARN] responders: {e}")
            try:
                result["ngos"] = fetch_ngos(lat, lon, place=place)
            except Exception as e:
                print(f"[WARN] ngos: {e}")
            msg = (
                f"Disaster Alert: {text[:120]}\n"
                f"Type: {disaster_type} | Severity: {severity} | Conf: {conf:.0%}"
                + (f"\nLocation: {place}" if place else "")
            )
            ok, err = send_sms(msg)
            result["sms_sent"]  = ok
            result["sms_error"] = None if ok else err

    return result


# ── CLIP zero-shot image analysis ─────────────────────────────────────────────
@app.post("/analyze/image")
async def analyze_image(file: UploadFile = File(...)):
    if clip_model is None or clip_processor is None:
        raise HTTPException(503, "CLIP model not loaded. Run: pip install transformers[torch]")
    try:
        contents = await file.read()
        image    = Image.open(io.BytesIO(contents)).convert("RGB")

        inputs = clip_processor(
            text=CLIP_DISASTER_LABELS,
            images=image,
            return_tensors="pt",
            padding=True,
        )
        inputs = {k: v.to(DEVICE) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = clip_model(**inputs)
            logits  = outputs.logits_per_image[0]
            probs   = torch.softmax(logits, dim=0).cpu().numpy()

        top_idx  = int(np.argmax(probs))
        top_conf = float(probs[top_idx])
        top_label = CLIP_DISASTER_LABELS[top_idx]

        is_disaster = top_idx in CLIP_DISASTER_INDICES and top_conf > 0.25

        # Map label index to disaster type
        type_map = {
            0: 'Flood', 1: 'Earthquake', 2: 'Fire', 3: 'Storm',
            4: 'Landslide', 5: 'Volcanic', 6: 'Flood', 7: 'Industrial',
        }
        disaster_type = type_map.get(top_idx, 'Other') if is_disaster else 'None'

        # Top 3 predictions
        top3_idx   = np.argsort(probs)[::-1][:3]
        top3 = [{"label": CLIP_DISASTER_LABELS[i], "confidence": round(float(probs[i]), 3)} for i in top3_idx]

        return {
            "is_disaster":   is_disaster,
            "confidence":    round(top_conf, 4),
            "disaster_type": disaster_type,
            "matched_label": top_label,
            "top3":          top3,
            "method":        "CLIP zero-shot",
        }
    except Exception as e:
        raise HTTPException(500, f"Image processing failed: {e}")


# ── Fake news ─────────────────────────────────────────────────────────────────
class FakeNewsRequest(BaseModel):
    text: str

@app.post("/analyze/fakenews")
def analyze_fakenews(req: FakeNewsRequest):
    pred, conf = predict_text(req.text.strip(), fakenews_model, fakenews_tok)
    if pred is None:
        raise HTTPException(503, "Fake news model not loaded")
    return {"is_fake": pred == 0, "label": "Fake" if pred == 0 else "Real", "confidence": round(conf, 4)}


class BatchFakeNewsRequest(BaseModel):
    tweets: list[str]

@app.post("/analyze/fakenews/batch")
def batch_fakenews(req: BatchFakeNewsRequest):
    results = []
    for t in req.tweets:
        pred, conf = predict_text(t.strip(), fakenews_model, fakenews_tok)
        results.append({
            "tweet":      t[:120],
            "label":      "Fake" if pred == 0 else "Real",
            "confidence": round(conf, 4) if conf else 0.0,
        })
    return {"results": results}
