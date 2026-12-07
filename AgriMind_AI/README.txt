AGRIMIND AI - SMART FARMING COMPANION
=====================================

FEATURES
- AI farming chatbot (English and Kannada response mode)
- Crop and soil screening tool
- Plant image upload and Gemini vision analysis (requires Gemini API key)
- Current weather lookup by town/district using Open-Meteo
- SQLite chat history
- Responsive web dashboard

REQUIREMENTS
- Python 3.10 or newer
- Internet connection
- Optional: Google Gemini API key for real AI responses and image analysis

RUN ON WINDOWS (VS CODE)
1. Extract AgriMind_AI.zip.
2. Open the extracted AgriMind_AI folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   python -m venv venv
5. Activate it:
   PowerShell: .\venv\Scripts\Activate.ps1
   If blocked, use Command Prompt terminal:
   venv\Scripts\activate
6. Install libraries:
   pip install -r requirements.txt
7. Open .env and paste your Gemini API key after GEMINI_API_KEY=
   Example: GEMINI_API_KEY=your_actual_key
   Keep this key private. Do not upload .env to GitHub.
8. Start:
   python app.py
9. Open in Chrome:
   http://127.0.0.1:5000

WITHOUT API KEY
The website still runs. Chat and crop recommendation use a limited demo fallback.
Gemini-powered open-ended answers and photo analysis require an API key.
Weather requires internet access.

IMPORTANT LIMITATIONS
- Crop suggestions are an initial screening, not a scientific crop suitability certificate.
- Image review is not a definitive plant disease diagnosis.
- Verify pesticide/fertilizer decisions with product labels and local agriculture experts.
- Weather is provided by Open-Meteo and can change.
- No live mandi/market price integration is included in this student prototype.

PROJECT STRUCTURE
AgriMind_AI/
  app.py
  requirements.txt
  .env
  .gitignore
  README.txt
  templates/index.html
  static/css/style.css
  static/js/script.js
  static/uploads/
  agrimind.db (created automatically on first run)
