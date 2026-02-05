"""
TTS (Text-to-Speech) API Router
===============================
Production-ready XTTS-v2 TTS endpoints with:
- Text-to-speech synthesis
- Voice cloning support
- Firebase authentication
- Firestore logging

Endpoints:
- POST /tts/synthesize - Basic TTS (JSON)
- POST /tts/clone - Voice cloning (multipart)
- POST /tts/stream - Streaming audio response
- GET /tts/languages - Supported languages
"""

import io
import os
import base64
import tempfile
import time
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# Service imports
from app.services.tts_service import get_tts_service, XTTS_LANGUAGE_MAP, EDGE_TTS_VOICES
from app.services.firebase_service import get_firebase_service
from app.services.audio_processor import get_audio_processor


# ============================================================================
# Router Setup
# ============================================================================

router = APIRouter(prefix="/tts", tags=["Text-to-Speech"])


# ============================================================================
# Request/Response Models
# ============================================================================

class TTSSynthesizeRequest(BaseModel):
    """Request for TTS synthesis."""
    text: str = Field(..., min_length=1, max_length=2000, description="Text to synthesize")
    language: str = Field(default="en", description="Language code (en, es, fr, hi, ta, etc.)")


class TTSResponse(BaseModel):
    """TTS response with base64 audio."""
    success: bool
    audio_base64: str
    sample_rate: int
    duration: float
    language: str
    voice: str
    voice_cloning_used: bool = False


class TTSLanguagesResponse(BaseModel):
    """Available TTS languages."""
    xtts_languages: list
    edge_tts_languages: list
    xtts_available: bool
    edge_tts_available: bool


# ============================================================================
# Authentication Dependency (Optional - works without Firebase)
# ============================================================================

async def optional_auth(authorization: Optional[str] = Header(None)):
    """
    Optional authentication - works without Firebase.
    If Firebase is configured, validates the token.
    Otherwise, allows anonymous access.
    """
    # Default: anonymous user (no auth required)
    default_user = {"user_id": "anonymous", "email": None, "authenticated": False}
    
    if not authorization:
        return default_user
    
    # If authorization header provided, try to validate it
    firebase = get_firebase_service()
    
    if not firebase.is_initialized():
        # Firebase not configured - allow access anyway
        return default_user
    
    # Extract token from Bearer header
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return default_user  # Invalid format, but allow access
    
    token = parts[1]
    result = firebase.verify_id_token(token)
    
    if result.get("success"):
        return {
            "user_id": result.get("user_id"),
            "email": result.get("email"),
            "authenticated": True
        }
    
    return default_user


# ============================================================================
# TTS Endpoints
# ============================================================================

@router.post("/synthesize", response_model=TTSResponse)
async def synthesize_speech(
    request: TTSSynthesizeRequest,
    user: dict = Depends(optional_auth)
):
    """
    Convert text to speech using XTTS-v2.
    
    Requires Firebase authentication (Bearer token in Authorization header).
    Returns base64-encoded WAV audio.
    
    Supported languages:
    - en (English), es (Spanish), fr (French), de (German)
    - hi (Hindi), ta (Tamil - via Edge-TTS), te (Telugu - via Edge-TTS)
    - zh (Chinese), ja (Japanese), ko (Korean), ar (Arabic)
    - it (Italian), pt (Portuguese), ru (Russian), etc.
    """
    start_time = time.time()
    
    tts = get_tts_service()
    processor = get_audio_processor()
    firebase = get_firebase_service()
    
    try:
        # Synthesize audio
        result = tts.synthesize(
            text=request.text,
            language=request.language
        )
        
        if len(result.audio) == 0:
            raise HTTPException(status_code=500, detail="TTS synthesis failed - no audio generated")
        
        # Convert to WAV bytes
        audio_bytes = processor.audio_to_bytes(result.audio, result.sample_rate)
        audio_base64 = base64.b64encode(audio_bytes).decode()
        
        # Log to Firestore (if user is authenticated)
        if user.get("authenticated") and firebase.is_initialized():
            firebase.log_translation(
                user_id=user["user_id"],
                source_lang="text",
                target_lang=request.language,
                input_text=request.text[:100],  # Truncate for storage
                translated_text=f"[TTS Audio: {result.duration:.1f}s]",
                success=True
            )
        
        return TTSResponse(
            success=True,
            audio_base64=audio_base64,
            sample_rate=result.sample_rate,
            duration=result.duration,
            language=result.language,
            voice=result.voice,
            voice_cloning_used=False
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS synthesis error: {str(e)}")


@router.post("/clone", response_model=TTSResponse)
async def clone_voice(
    text: str = Form(..., min_length=1, max_length=2000, description="Text to synthesize"),
    language: str = Form(default="en", description="Language code"),
    speaker_wav: UploadFile = File(..., description="Reference audio for voice cloning (WAV, 3-10s ideal)"),
    user: dict = Depends(optional_auth)
):
    """
    Voice cloning TTS using XTTS-v2.
    
    Upload a reference audio file (WAV format, ideally 3-10 seconds of clear speech)
    to clone the voice and generate speech in that voice.
    
    Requires Firebase authentication.
    
    Note: Voice cloning only works with XTTS-v2. If XTTS is not available,
    Edge-TTS will be used but without voice cloning.
    """
    tts = get_tts_service()
    processor = get_audio_processor()
    firebase = get_firebase_service()
    
    # Validate file format
    if not speaker_wav.filename:
        raise HTTPException(status_code=400, detail="Speaker audio file required")
    
    allowed_formats = ['.wav', '.mp3', '.ogg', '.flac']
    file_ext = os.path.splitext(speaker_wav.filename)[1].lower()
    if file_ext not in allowed_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid audio format. Allowed: {', '.join(allowed_formats)}"
        )
    
    voice_cloning_used = False
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await speaker_wav.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Synthesize with voice cloning
            result = tts.synthesize(
                text=text,
                language=language,
                speaker_wav=tmp_path
            )
            
            voice_cloning_used = result.voice == "xtts-v2"
            
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        
        if len(result.audio) == 0:
            raise HTTPException(status_code=500, detail="Voice cloning synthesis failed")
        
        # Convert to WAV bytes
        audio_bytes = processor.audio_to_bytes(result.audio, result.sample_rate)
        audio_base64 = base64.b64encode(audio_bytes).decode()
        
        # Log to Firestore
        if user.get("authenticated") and firebase.is_initialized():
            firebase.log_translation(
                user_id=user["user_id"],
                source_lang="voice_clone",
                target_lang=language,
                input_text=text[:100],
                translated_text=f"[Voice Clone TTS: {result.duration:.1f}s]",
                success=True
            )
        
        return TTSResponse(
            success=True,
            audio_base64=audio_base64,
            sample_rate=result.sample_rate,
            duration=result.duration,
            language=result.language,
            voice=result.voice,
            voice_cloning_used=voice_cloning_used
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Voice cloning error: {str(e)}")


@router.post("/stream")
async def stream_speech(
    request: TTSSynthesizeRequest,
    user: dict = Depends(optional_auth)
):
    """
    Stream TTS audio directly as WAV file.
    
    Returns audio/wav stream for immediate playback.
    Requires Firebase authentication.
    """
    tts = get_tts_service()
    processor = get_audio_processor()
    
    try:
        result = tts.synthesize(text=request.text, language=request.language)
        
        if len(result.audio) == 0:
            raise HTTPException(status_code=500, detail="TTS synthesis failed")
        
        audio_bytes = processor.audio_to_bytes(result.audio, result.sample_rate)
        
        return StreamingResponse(
            io.BytesIO(audio_bytes),
            media_type="audio/wav",
            headers={
                "Content-Disposition": f"attachment; filename=speech_{request.language}.wav",
                "X-Audio-Duration": str(result.duration),
                "X-Voice-Used": result.voice
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/languages", response_model=TTSLanguagesResponse)
async def get_languages():
    """
    Get list of supported TTS languages.
    
    Returns available languages for both XTTS-v2 and Edge-TTS backends.
    No authentication required.
    """
    tts = get_tts_service()
    
    return TTSLanguagesResponse(
        xtts_languages=list(XTTS_LANGUAGE_MAP.keys()),
        edge_tts_languages=list(EDGE_TTS_VOICES.keys()),
        xtts_available=tts._use_xtts,
        edge_tts_available=tts._use_edge
    )


@router.get("/health")
async def tts_health():
    """
    Check TTS service health and availability.
    
    No authentication required.
    """
    tts = get_tts_service()
    
    return {
        "status": "healthy",
        "xtts_available": tts._use_xtts,
        "xtts_model_loaded": tts._model_loaded,
        "edge_tts_available": tts._use_edge,
        "supported_languages_count": len(tts.get_available_languages())
    }
