# Routers module exports
from .chat import router as chat_router
from .api import router as api_router
from .auth import router as auth_router
from .translation import translation_router
from .realtime_translation import router as realtime_router
from .tts import router as tts_router
from .asr import router as asr_router

__all__ = [
    "chat_router", 
    "api_router", 
    "auth_router", 
    "translation_router", 
    "realtime_router", 
    "tts_router",
    "asr_router"
]


