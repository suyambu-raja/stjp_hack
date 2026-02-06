from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.core import get_settings
from app.routers import chat_router, api_router, auth_router, translation_router, realtime_router, tts_router, asr_router, signaling_router, audio_processing_router, grammar_router, wav2lip_router
from app.services import get_nllb_service, get_tts_service, get_asr_service, get_memory_db, get_nemo_asr_service, get_asr_router
from app.services.firebase_service import get_firebase_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    settings = get_settings()
    print(f"🚀 EchoLive Backend starting...")
    print(f"📍 Running on http://{settings.host}:{settings.port}")
    
    # Initialize Memory DB
    db = get_memory_db()
    print("📁 In-Memory Storage ready")
    
    # Initialize Firebase (Optional)
    print("\n🔐 Initializing Firebase...")
    firebase_service = get_firebase_service()
    if firebase_service.initialize():
        print("✅ Firebase Admin SDK ready!")
    else:
        print("⚠️ Firebase not configured (optional feature)")
    
    # Initialize NLLB Translation Model
    print("\n📥 Initializing NLLB Translation Model...")
    nllb_service = get_nllb_service()
    hf_api_key = os.getenv("HF_API_KEY")
    if nllb_service.load_model(api_key=hf_api_key):
        print("✅ NLLB Translation Model ready!")
    
    # Initialize TTS (XTTS-v2) Model
    print("\n🔊 Initializing TTS Service...")
    tts_service = get_tts_service()
    tts_service.load_model()
    
    # Initialize ASR (Whisper) Service
    print("\n🎙️ Initializing ASR Services...")
    asr_service = get_asr_service()
    asr_service.load_model()
    
    # Initialize NeMo ASR (optional - for English)
    print("\n🎙️ Initializing NeMo ASR (English)...")
    try:
        nemo_service = get_nemo_asr_service()
        # Only load if explicitly enabled (resource heavy)
        load_nemo = os.getenv("ENABLE_NEMO_ASR", "false").lower() == "true"
        if load_nemo:
            if nemo_service.load_model():
                print("✅ NeMo ASR ready!")
            else:
                print("⚠️ NeMo ASR failed to load (Whisper fallback available)")
        else:
            print("ℹ️ NeMo ASR disabled (set ENABLE_NEMO_ASR=true to enable)")
    except Exception as e:
        print(f"⚠️ NeMo ASR not available: {e}")
    
    # Initialize ASR Router
    print("\n🔀 Initializing ASR Router...")
    router = get_asr_router()
    print("✅ ASR Router ready!")
    
    print("\n" + "="*50)
    print("✅ EchoLive Backend is ready!")
    print("="*50 + "\n")
    
    yield
    print("👋 EchoLive Backend shutting down...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title="EchoLive Backend API",
        description="Backend API for EchoLive - AI-powered live captioning and translation platform",
        version="1.0.0",
        lifespan=lifespan
    )
    
    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(api_router)
    app.include_router(chat_router)
    app.include_router(auth_router)
    app.include_router(translation_router)
    app.include_router(realtime_router)
    app.include_router(tts_router)
    app.include_router(asr_router)
    app.include_router(signaling_router)
    app.include_router(audio_processing_router)
    app.include_router(grammar_router)
    app.include_router(wav2lip_router)
    
    @app.get("/")
    async def root():
        return {
            "message": "Welcome to EchoLive Backend",
            "version": "1.0.0",
            "docs": "/docs",
            "status": "running"
        }
    
    @app.get("/api/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy", "service": "echolive-backend"}
    
    return app


app = create_app()

