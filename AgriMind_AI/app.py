import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "agrimind-dev-key-change-me")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

DB_PATH = "agrimind.db"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT, user_message TEXT, bot_reply TEXT,
            created_at TEXT
        )""")

init_db()

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        from google import genai
        return genai.Client(api_key=api_key)
    except Exception:
        return None

def ask_gemini(prompt, image_bytes=None, mime_type=None):
    client = get_gemini_client()
    if not client:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    try:
        contents = [prompt]
        if image_bytes:
            from google.genai import types
            contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type or "image/jpeg"))
        response = client.models.generate_content(model=model, contents=contents)
        return (response.text or "").strip()
    except Exception as exc:
        app.logger.exception("Gemini request failed: %s", exc)
        return None

def fallback_answer(message, language):
    msg = message.lower()
    if language == "kn":
        if any(w in msg for w in ["tomato", "ಟೊಮ್ಯಾಟೊ", "ಟೊಮೇಟೊ"]):
            return "ಟೊಮ್ಯಾಟೊ ಎಲೆಗಳು ಹಳದಿಯಾಗಲು ನೀರು ಹೆಚ್ಚು ಆಗುವುದು, ಪೋಷಕಾಂಶಗಳ ಕೊರತೆ ಅಥವಾ ರೋಗ ಕಾರಣವಾಗಿರಬಹುದು. ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ, ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಗಮನಿಸಿ. ಸಾಧ್ಯವಾದರೆ ಸ್ಪಷ್ಟವಾದ ಎಲೆಯ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. ನಿಖರ ಸಲಹೆಗೆ ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ."
        return "ನಮಸ್ಕಾರ! ನಾನು AgriMind AI ಕೃಷಿ ಸಹಾಯಕ. ಬೆಳೆ, ಮಣ್ಣು, ನೀರಾವರಿ, ಕೀಟಗಳು ಅಥವಾ ಹವಾಮಾನದ ಬಗ್ಗೆ ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ. ನಿಮ್ಮ ಹೊಲದ ಸ್ಥಳ ಮತ್ತು ಬೆಳೆಯ ಹಂತವನ್ನು ತಿಳಿಸಿದರೆ ಹೆಚ್ಚು ಉಪಯುಕ್ತ ಸಲಹೆ ನೀಡಬಹುದು."
    if any(w in msg for w in ["yellow", "tomato", "leaf"]):
        return "Yellow leaves can be caused by overwatering, nutrient deficiency, pests or disease. Check soil moisture and inspect both sides of the leaves. Upload a clear photo for a more useful assessment. Avoid applying pesticides until the cause is confirmed."
    return ("Hello! I'm AgriMind AI, your farming assistant. I can help with crop care, soil health, irrigation, "
            "pests, weather-aware planning and general farming questions. Tell me your crop, location and growth stage "
            "so I can tailor the guidance. For high-risk crop problems, confirm advice with a local agriculture officer.")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    language = data.get("language", "en")
    if not message:
        return jsonify({"error": "Please enter a question."}), 400
    lang_name = "Kannada" if language == "kn" else "English"
    prompt = f"""You are AgriMind AI, a careful agricultural information assistant for farmers.
Answer in {lang_name}, in simple language and practical steps.
Ask clarifying questions if crop, location, growth stage or symptoms are missing.
Do not invent live weather, market prices, or guaranteed diagnoses.
For pesticide/fertilizer recommendations, avoid unsafe exact dosages unless clearly supported by a verified product label and local guidance. Encourage local agricultural extension advice for serious disease outbreaks.
User question: {message}"""
    reply = ask_gemini(prompt) or fallback_answer(message, language)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("INSERT INTO chat_history(language,user_message,bot_reply,created_at) VALUES(?,?,?,?)",
                     (language, message, reply, datetime.now().isoformat(timespec="seconds")))
    return jsonify({"reply": reply, "mode": "gemini" if get_gemini_client() else "demo"})

@app.route("/api/crop", methods=["POST"])
def crop():
    data = request.get_json(silent=True) or {}
    try:
        n = float(data.get("nitrogen", 50)); p = float(data.get("phosphorus", 50))
        k = float(data.get("potassium", 50)); ph = float(data.get("ph", 6.5))
        rain = float(data.get("rainfall", 100))
    except (TypeError, ValueError):
        return jsonify({"error": "Please enter valid numeric soil values."}), 400

    details = f"Soil values: nitrogen={n}, phosphorus={p}, potassium={k}, pH={ph}, rainfall={rain} mm."
    prompt = ("You are an agricultural advisory assistant. Based on these soil and rainfall values, suggest 3 "
              "potentially suitable crops and explain limitations. Do not claim certainty; soil texture, season, "
              "temperature, irrigation and local conditions also matter. Recommend a soil test and local agronomist "
              "confirmation. Give a concise answer. " + details)
    reply = ask_gemini(prompt)
    if not reply:
        if ph < 5.5:
            ph_note = "The soil is acidic; check local lime recommendations with a soil laboratory."
        elif ph > 7.5:
            ph_note = "The soil is alkaline; check micronutrient availability with a soil laboratory."
        else:
            ph_note = "The entered pH is within a commonly suitable range for many crops."
        if rain < 50:
            choices = "millets, pulses and other locally adapted drought-tolerant crops"
        elif rain > 180:
            choices = "rice (where water and soil conditions suit), maize or locally adapted crops"
        else:
            choices = "maize, pulses, groundnut or other crops suited to your local season"
        reply = (f"Initial screening (not a definitive recommendation): {choices}. {ph_note} "
                 "Crop choice also depends on soil texture, season, temperature, irrigation and local market. "
                 "Please confirm with a soil test and your local agriculture department.")
    return jsonify({"reply": reply, "mode": "gemini" if get_gemini_client() else "screening"})

@app.route("/api/disease", methods=["POST"])
def disease():
    image = request.files.get("image")
    language = request.form.get("language", "en")
    if not image or not image.filename:
        return jsonify({"error": "Please choose a crop image."}), 400
    ext = image.filename.rsplit(".", 1)[-1].lower() if "." in image.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Use JPG, JPEG, PNG or WEBP images."}), 400
    raw = image.read()
    if len(raw) > 8 * 1024 * 1024:
        return jsonify({"error": "Image must be smaller than 8 MB."}), 400
    mime = image.mimetype or "image/jpeg"
    lang_name = "Kannada" if language == "kn" else "English"
    prompt = (f"Inspect this crop/plant photo and respond in {lang_name}. Describe visible symptoms, list possible "
              "causes with uncertainty, and give safe next steps. Do not claim a definitive diagnosis from an image. "
              "Do not prescribe pesticide dosage. Ask for crop name, location and symptom history if needed. "
              "Recommend local agricultural expert confirmation before treatment.")
    reply = ask_gemini(prompt, raw, mime)
    if not reply:
        reply = ("Image received. AI image diagnosis is unavailable until a valid Gemini API key is added to the .env file. "
                 "For now, inspect both sides of the leaves, note whether symptoms start on old or new leaves, check soil "
                 "moisture, and consult a local agriculture officer before applying treatment.")
    return jsonify({"reply": reply, "mode": "gemini" if get_gemini_client() else "image-upload-demo"})

@app.route("/api/weather", methods=["GET"])
def weather():
    city = (request.args.get("city") or "Bengaluru").strip()
    try:
        import requests
        geo = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                           params={"name": city, "count": 1, "language": "en", "format": "json"}, timeout=8)
        geo.raise_for_status()
        results = geo.json().get("results") or []
        if not results:
            return jsonify({"error": "Location not found. Try another town or district."}), 404
        place = results[0]
        forecast = requests.get("https://api.open-meteo.com/v1/forecast",
            params={"latitude": place["latitude"], "longitude": place["longitude"],
                    "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
                    "daily": "precipitation_probability_max,precipitation_sum",
                    "timezone": "auto", "forecast_days": 1}, timeout=8)
        forecast.raise_for_status()
        result = forecast.json()
        current = result.get("current", {})
        daily = result.get("daily", {})
        return jsonify({"city": place.get("name"), "country": place.get("country"),
                        "temperature": current.get("temperature_2m"),
                        "humidity": current.get("relative_humidity_2m"),
                        "precipitation": current.get("precipitation"),
                        "wind": current.get("wind_speed_10m"),
                        "rain_chance": (daily.get("precipitation_probability_max") or [None])[0],
                        "rain_sum": (daily.get("precipitation_sum") or [None])[0],
                        "unit": result.get("current_units", {})})
    except Exception:
        return jsonify({"error": "Weather service is temporarily unavailable. Please try again."}), 502

@app.route("/api/history")
def history():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT user_message, bot_reply, created_at FROM chat_history ORDER BY id DESC LIMIT 10").fetchall()
    return jsonify({"history": [{"question": r[0], "answer": r[1], "date": r[2]} for r in rows]})

if __name__ == "__main__":
    app.run(debug=True)
