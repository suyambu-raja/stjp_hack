from fastapi import APIRouter, HTTPException
from app.models import (
    ChatRequest,
    ChatResponse,
    TranslationRequest,
    TranslationResponse,
    HealthResponse
)
from app.services import gemini_service, get_asr_service, get_nllb_service, get_tts_service

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0"
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """REST endpoint for chat (alternative to WebSocket)."""
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be empty")
    
    response_text = await gemini_service.chat_response(request.content, request.lang)
    
    return ChatResponse(
        content=response_text,
        lang=request.lang
    )


@router.post("/summarize")
async def summarize(transcript: str):
    """Summarize a conversation transcript."""
    if not transcript.strip():
        raise HTTPException(status_code=400, detail="Transcript cannot be empty")
    
    summary = await gemini_service.summarize_conversation(transcript)
    
    if not summary:
        raise HTTPException(status_code=500, detail="Could not generate summary")
    
    return {"summary": summary}


@router.post("/polish")
async def polish_text(text: str):
    """Polish and improve text."""
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    polished = await gemini_service.polish_text(text)
    
    return {"original": text, "polished": polished or text}


@router.post("/translate", response_model=TranslationResponse)
async def translate(request: TranslationRequest):
    """Translate text to target language."""
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    translated = await gemini_service.translate_text(request.text, request.target_lang)
    
    if not translated:
        raise HTTPException(status_code=500, detail="Translation failed")
    
    return TranslationResponse(
        original_text=request.text,
        translated_text=translated,
        source_lang=request.source_lang,
        target_lang=request.target_lang
    )


@router.get("/status")
async def api_status():
    """Get API status and available services - comprehensive pipeline check."""
    asr_service = get_asr_service()
    nllb_service = get_nllb_service()
    tts_service = get_tts_service()
    
    # Check all services
    transcription_available = asr_service.client is not None or asr_service.local_model is not None
    nllb_available = nllb_service._model_loaded if hasattr(nllb_service, '_model_loaded') else False
    tts_xtts_available = tts_service._use_xtts and tts_service._model_loaded if hasattr(tts_service, '_use_xtts') else False
    tts_edge_available = tts_service._use_edge if hasattr(tts_service, '_use_edge') else True
    
    # Pipeline status
    pipeline_status = {
        "webrtc": {
            "status": "partial",
            "backend": "websocket_signaling",
            "note": "WebSocket signaling available, Pion not implemented"
        },
        "noise_suppression": {
            "status": "partial",
            "backend": "noisereduce_spectral_gating",
            "note": "Using spectral gating, RNNoise not implemented"
        },
        "vad": {
            "status": "available",
            "backend": "silero_vad",
            "note": "Silero VAD model with torch"
        },
        "language_detection": {
            "status": "available",
            "backend": "whisper",
            "note": "Via Whisper ASR, FastText not implemented"
        },
        "asr": {
            "status": "available" if transcription_available else "unavailable",
            "backends": {
                "openai_whisper_api": asr_service.client is not None,
                "local_whisper": asr_service.local_model is not None,
                "nemo": False  # Not implemented
            },
            "active_model": "whisper-base" if asr_service.local_model else ("openai-api" if asr_service.client else "none")
        },
        "text_normalization": {
            "status": "available",
            "backend": "custom_normalizer",
            "note": "TextNormalizer class in asr_service"
        },
        "grammar_correction": {
            "status": "available",
            "backend": "t5_grammar",
            "model": "vennify/t5-base-grammar-correction"
        },
        "translation": {
            "status": "available" if nllb_available else "unavailable",
            "backend": "nllb",
            "model": "facebook/nllb-200-distilled-600M" if nllb_available else "not_loaded",
            "languages": 56 if nllb_available else 0
        },
        "tts": {
            "status": "available",
            "backends": {
                "xtts_v2": tts_xtts_available,
                "edge_tts": tts_edge_available
            },
            "active": "xtts-v2" if tts_xtts_available else ("edge-tts" if tts_edge_available else "none"),
            "voice_cloning": tts_xtts_available
        },
        "wav2lip": {
            "status": "not_implemented",
            "backend": None,
            "note": "Lip-sync video generation not implemented"
        },
        "emotion_recognition": {
            "status": "available",
            "backend": "speechbrain",
            "model": "wav2vec2-IEMOCAP"
        }
    }
    
    return {
        "status": "online",
        "services": {
            "gemini": gemini_service.is_available,
            "chat": True,
            "translation_gemini": gemini_service.is_available,
            "translation_nllb": nllb_available,
            "transcription": transcription_available,
            "tts": tts_edge_available or tts_xtts_available
        },
        "pipeline": pipeline_status,
        "models": {
            "nllb_loaded": nllb_available,
            "nllb_model": "facebook/nllb-200-distilled-600M" if nllb_available else "not loaded",
            "asr_loaded": transcription_available,
            "tts_loaded": tts_xtts_available or tts_edge_available
        }
    }


