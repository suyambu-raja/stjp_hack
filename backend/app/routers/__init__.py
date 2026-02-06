# Routers module exports
from .chat import router as chat_router
from .api import router as api_router
from .auth import router as auth_router
from .translation import translation_router
from .realtime_translation import router as realtime_router
from .tts import router as tts_router
from .asr import router as asr_router
from .signaling import router as signaling_router
from .audio_processing import router as audio_processing_router
from .grammar import router as grammar_router
from .wav2lip import router as wav2lip_router

__all__ = [
    "chat_router", 
    "api_router", 
    "auth_router", 
    "translation_router", 
    "realtime_router", 
    "tts_router",
    "asr_router",
    "signaling_router",
    "audio_processing_router",
    "grammar_router",
    "wav2lip_router"
]


