# EchoLive Backend

FastAPI backend for EchoLive - AI-powered live captioning, speech translation, and voice cloning platform.

## Features

- 🌍 **Multilingual Translation** - 200+ languages via NLLB-200 model
- 🎤 **AI Chat** - Real-time chat with AI assistant
- ✨ **Text Processing** - Summarization and text polishing
- 🔐 **Firebase Auth** - Optional authentication and logging
- 📡 **WebSocket** - Real-time communication support

## Setup

1. **Create virtual environment** (already done):
   ```bash
   python -m venv venv
   ```

2. **Activate virtual environment**:
   - Windows: `.\venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   
   > ⚠️ **Note**: PyTorch and Transformers are large packages (~2-3GB). Installation may take 5-10 minutes.

4. **Configure environment variables**:
   - Copy `.env.example` to `.env`
   - Add your API keys to `.env`

5. **Run the server**:
   ```bash
   python run.py
   ```
   Or:
   ```bash
   python -m uvicorn app.main:app --reload
   ```

   > ⚠️ **First Run**: The NLLB model (~2.4GB) will be downloaded on first startup. This may take 2-5 minutes.

## API Endpoints

### Translation API (NLLB-200)
- `POST /translate` - Translate text between languages
- `POST /translate/batch` - Batch translate multiple texts
- `GET /translate/languages` - Get supported languages
- `GET /translate/health` - Translation service health check
- `GET /translate/history` - Get user's translation history (requires auth)

### REST API
- `GET /` - Root endpoint
- `GET /api/health` - Health check
- `GET /api/status` - API status and available services
- `POST /api/chat` - Chat with AI assistant
- `POST /api/summarize` - Summarize conversation
- `POST /api/polish` - Polish text

### WebSocket
- `WS /ws/echolive-chat` - Real-time chat connection

## Translation Example

### cURL Request
```bash
curl -X POST "http://localhost:8000/translate" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, how are you?",
    "source_lang": "eng_Latn",
    "target_lang": "tam_Taml"
  }'
```

### Response
```json
{
  "translated_text": "வணக்கம், நீங்கள் எப்படி இருக்கிறீர்கள்?",
  "source_lang": "eng_Latn",
  "target_lang": "tam_Taml",
  "source_language_name": "English",
  "target_language_name": "Tamil"
}
```

### With Firebase Authentication
```bash
curl -X POST "http://localhost:8000/translate" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FIREBASE_ID_TOKEN" \
  -d '{
    "text": "Hello, how are you?",
    "source_lang": "eng_Latn",
    "target_lang": "hin_Deva"
  }'
```

## Supported Languages (Selected)

| Code | Language |
|------|----------|
| eng_Latn | English |
| hin_Deva | Hindi |
| tam_Taml | Tamil |
| tel_Telu | Telugu |
| kan_Knda | Kannada |
| mal_Mlym | Malayalam |
| mar_Deva | Marathi |
| ben_Beng | Bengali |
| guj_Gujr | Gujarati |
| pan_Guru | Punjabi |
| fra_Latn | French |
| deu_Latn | German |
| spa_Latn | Spanish |
| zho_Hans | Chinese (Simplified) |
| jpn_Jpan | Japanese |
| kor_Hang | Korean |
| arb_Arab | Arabic |

**Full list**: Call `GET /translate/languages` for all 200+ supported languages.

## Firebase Setup (Optional)

Firebase provides authentication and translation logging.

1. Create a Firebase project at https://console.firebase.google.com
2. Go to Project Settings > Service Accounts
3. Click "Generate new private key"
4. Save as `firebase-credentials.json` in the backend directory

Or set environment variables:
```env
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY=your-private-key
FIREBASE_CLIENT_EMAIL=your-client-email
```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py               # Settings & configuration
│   │   ├── database.py             # Database setup
│   │   └── security.py             # Auth utilities
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py              # Pydantic schemas
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── api.py                  # REST API routes
│   │   ├── auth.py                 # Auth routes
│   │   ├── chat.py                 # WebSocket routes
│   │   └── translation.py          # Translation API routes
│   └── services/
│       ├── __init__.py
│       ├── gemini_service.py       # Google Gemini API
│       ├── openai_service.py       # OpenAI API
│       ├── nllb_translation_service.py  # NLLB-200 Translation
│       └── firebase_service.py     # Firebase Auth & Firestore
├── venv/                           # Virtual environment
├── .env                            # Environment variables
├── .env.example                    # Example environment file
├── firebase-credentials.json       # Firebase credentials (optional)
├── requirements.txt                # Python dependencies
├── run.py                          # Entry point
└── README.md                       # This file
```

## Environment Variables

```env
# Required
GEMINI_API_KEY=your-gemini-api-key
HF_API_KEY=your-huggingface-api-key

# Optional
OPENAI_API_KEY=your-openai-api-key
FIREBASE_CREDENTIALS_PATH=./firebase-credentials.json

# Server Config
HOST=0.0.0.0
PORT=8000
DEBUG=True
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```
