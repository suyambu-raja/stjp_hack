from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.core import get_settings, init_db
from app.routers import chat_router, api_router, auth_router, translation_router
from app.services import get_nllb_service, get_firebase_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    settings = get_settings()
    print(f"🚀 EchoLive Backend starting...")
    print(f"📍 Running on http://{settings.host}:{settings.port}")
    print(f"🔑 Gemini API: {'✅ Configured' if settings.gemini_api_key else '❌ Not configured'}")
    print(f"🔑 OpenAI API: {'✅ Configured' if settings.openai_api_key else '❌ Not configured'}")
    print(f"🔑 HuggingFace API: {'✅ Configured' if os.getenv('HF_API_KEY') else '❌ Not configured'}")
    
    # Initialize database
    init_db()
    print("🗄️ Database initialized")
    
    # Initialize Firebase (optional - will work without it)
    firebase_service = get_firebase_service()
    firebase_service.initialize()
    
    # Initialize NLLB Translation Model (loaded once at startup)
    print("\n📥 Initializing NLLB Translation Model...")
    print("   ⚠️ This may take 2-5 minutes on first run to download the model (~2.4GB)")
    nllb_service = get_nllb_service()
    hf_api_key = os.getenv("HF_API_KEY")
    if nllb_service.load_model(api_key=hf_api_key):
        print("✅ NLLB Translation Model ready!")
    else:
        print("⚠️ NLLB Model failed to load. Translation features will be unavailable.")
    
    yield
    # Shutdown
    print("👋 EchoLive Backend shutting down...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title="EchoLive Backend API",
        description="""
        Backend API for EchoLive - AI-powered live captioning, 
        speech translation, and voice cloning platform.
        
        ## Features
        - 🎤 Real-time chat with AI assistant
        - 🌍 Multi-language translation (200+ languages via NLLB-200)
        - ✨ Text polishing and summarization
        - 📡 WebSocket support for live communication
        - 🔐 Firebase authentication support
        """,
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
    app.include_router(translation_router)  # New: Translation endpoints
    
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Welcome to EchoLive Backend API",
            "docs": "/docs",
            "health": "/api/health",
            "translation": {
                "endpoint": "/translate",
                "languages": "/translate/languages",
                "health": "/translate/health"
            }
        }
    
    return app


# Create the app instance
app = create_app()
