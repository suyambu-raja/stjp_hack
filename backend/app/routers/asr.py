"""
ASR API Router
==============
REST API endpoints for Automatic Speech Recognition with:
- Whisper + NeMo smart routing
- Firebase authentication
- Firestore logging
- Real-time and batch modes

Endpoints:
- POST /asr/transcribe - Main transcription endpoint
- GET /asr/status - Service status
- GET /asr/models - Available models
"""

import io
import time
import wave
import base64
from typing import Optional, List
from enum import Enum

import numpy as np
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Header, status
from pydantic import BaseModel, Field

# Import services
from app.services.asr_router_service import (
    get_asr_router,
    ASRRouterService,
    ASRModel,
    TranscriptionMode,
    RouterTranscriptionResult
)
from app.routers.auth import get_current_user, get_optional_user
from app.models.user_schemas import UserResponse

# Firebase/Firestore (optional)
try:
    from app.services.firebase_service import firebase_service
    FIREBASE_AVAILABLE = firebase_service.is_initialized if hasattr(firebase_service, 'is_initialized') else False
except ImportError:
    FIREBASE_AVAILABLE = False

# Memory DB for logging when Firestore unavailable
from app.services.memory_db import get_memory_db, MemoryDB


router = APIRouter(prefix="/asr", tags=["ASR - Speech Recognition"])


# ============================================================================
# Request/Response Models
# ============================================================================

class TranscriptionRequest(BaseModel):
    """Request for audio transcription."""
    audio_base64: Optional[str] = Field(None, description="Base64 encoded audio (WAV/PCM, 16kHz mono)")
    mode: str = Field(default="realtime", pattern="^(realtime|batch)$")
    force_model: Optional[str] = Field(None, pattern="^(whisper|nemo|auto)$")
    language_hint: Optional[str] = Field(None, description="Optional language hint (e.g., 'en', 'es')")
    
    class Config:
        schema_extra = {
            "example": {
                "audio_base64": "<base64_encoded_audio>",
                "mode": "realtime",
                "force_model": "auto",
                "language_hint": None
            }
        }


class TranscriptionResponse(BaseModel):
    """Response from transcription."""
    transcript: str
    language: str
    language_confidence: float
    model_used: str
    confidence: float
    duration_seconds: float
    latency_ms: float
    audio_quality: str
    routing_reason: str
    success: bool
    error: Optional[str] = None
    
    class Config:
        schema_extra = {
            "example": {
                "transcript": "Hello, how are you today?",
                "language": "en",
                "language_confidence": 0.98,
                "model_used": "nemo",
                "confidence": 0.95,
                "duration_seconds": 2.5,
                "latency_ms": 150.5,
                "audio_quality": "clean",
                "routing_reason": "English + clean audio → NeMo (optimal)",
                "success": True,
                "error": None
            }
        }


class ASRStatusResponse(BaseModel):
    """ASR service status."""
    status: str
    whisper: dict
    nemo: dict
    routing_rules: dict


# ============================================================================
# Helper Functions
# ============================================================================

def decode_audio_base64(audio_base64: str) -> tuple:
    """
    Decode base64 audio to numpy array.
    
    Returns:
        Tuple of (audio_array, sample_rate)
    """
    try:
        # Decode base64
        audio_bytes = base64.b64decode(audio_base64)
        
        # Try to read as WAV
        try:
            audio_io = io.BytesIO(audio_bytes)
            with wave.open(audio_io, 'rb') as wf:
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                audio_data = wf.readframes(n_frames)
                
                # Convert to numpy
                audio = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
                return audio, sample_rate
                
        except wave.Error:
            # Assume raw PCM 16kHz mono int16
            audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            return audio, 16000
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid audio data: {str(e)}"
        )


async def log_transcription(
    db: MemoryDB,
    user_id: Optional[int],
    result: RouterTranscriptionResult
):
    """Log transcription to database."""
    try:
        # Log to memory DB
        db.log_entry("asr_transcriptions", {
            "user_id": user_id,
            "language": result.language,
            "transcript": result.text[:500] if result.text else "",  # Truncate for storage
            "model_used": result.model_used,
            "audio_duration": result.duration,
            "latency_ms": result.latency_ms,
            "audio_quality": result.audio_quality,
            "success": result.success,
            "error": result.error
        })
        
        # Also log to Firestore if available
        if FIREBASE_AVAILABLE and firebase_service.firestore_client:
            firebase_service.firestore_client.collection("asr_logs").add({
                "user_id": str(user_id) if user_id else "anonymous",
                "language": result.language,
                "transcript": result.text[:500] if result.text else "",
                "model_used": result.model_used,
                "audio_duration": result.duration,
                "latency_ms": result.latency_ms,
                "timestamp": time.time()
            })
            
    except Exception as e:
        print(f"⚠️ Failed to log transcription: {e}")


# ============================================================================
# API Endpoints
# ============================================================================

@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    request: TranscriptionRequest,
    asr_router: ASRRouterService = Depends(get_asr_router),
    db: MemoryDB = Depends(get_memory_db),
    user: Optional[UserResponse] = Depends(get_optional_user)
):
    """
    Transcribe audio using smart ASR routing.
    
    Automatically selects between Whisper and NeMo based on:
    - Detected language (English → NeMo preferred)
    - Audio quality (clean → NeMo, noisy → Whisper)
    - Request mode (realtime/batch)
    
    Authentication: Optional (logs user_id if authenticated)
    
    Request Body:
    - audio_base64: Base64 encoded audio (WAV or raw PCM, 16kHz mono)
    - mode: "realtime" or "batch"
    - force_model: "whisper", "nemo", or "auto"
    - language_hint: Optional language code
    """
    # Validate audio input
    if not request.audio_base64:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No audio data provided. Send audio_base64 field."
        )
    
    # Decode audio
    audio, sample_rate = decode_audio_base64(request.audio_base64)
    
    # Validate audio length
    duration = len(audio) / sample_rate
    if duration < 0.1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio too short (minimum 0.1 seconds)"
        )
    if duration > 300:  # 5 minutes max
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio too long (maximum 5 minutes)"
        )
    
    # Parse mode and model
    mode = TranscriptionMode.REALTIME if request.mode == "realtime" else TranscriptionMode.BATCH
    force_model = None
    if request.force_model:
        force_model = ASRModel(request.force_model) if request.force_model != "auto" else None
    
    # Transcribe
    try:
        result = await asr_router.transcribe_async(
            audio=audio,
            sample_rate=sample_rate,
            mode=mode,
            force_model=force_model
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(e)}"
        )
    
    # Log to database
    await log_transcription(db, user.id if user else None, result)
    
    return TranscriptionResponse(
        transcript=result.text,
        language=result.language,
        language_confidence=result.language_confidence,
        model_used=result.model_used,
        confidence=result.confidence,
        duration_seconds=result.duration,
        latency_ms=result.latency_ms,
        audio_quality=result.audio_quality,
        routing_reason=result.routing_reason,
        success=result.success,
        error=result.error
    )


@router.post("/transcribe/file")
async def transcribe_audio_file(
    file: UploadFile = File(..., description="Audio file (WAV, MP3, FLAC)"),
    mode: str = "batch",
    force_model: Optional[str] = None,
    asr_router: ASRRouterService = Depends(get_asr_router),
    db: MemoryDB = Depends(get_memory_db),
    user: Optional[UserResponse] = Depends(get_optional_user)
):
    """
    Transcribe audio from uploaded file.
    
    Supports: WAV, MP3, FLAC, OGG, M4A
    Max file size: 25MB
    Max duration: 5 minutes
    """
    # Validate file type
    allowed_types = [
        "audio/wav", "audio/wave", "audio/x-wav",
        "audio/mp3", "audio/mpeg",
        "audio/flac", "audio/x-flac",
        "audio/ogg", "audio/m4a", "audio/mp4"
    ]
    
    if file.content_type and file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported audio format: {file.content_type}"
        )
    
    # Read file
    try:
        contents = await file.read()
        
        # Check file size (25MB max)
        if len(contents) > 25 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File too large (maximum 25MB)"
            )
        
        # Try to decode audio
        audio_io = io.BytesIO(contents)
        
        # Use wave for WAV files
        if file.filename and file.filename.lower().endswith('.wav'):
            with wave.open(audio_io, 'rb') as wf:
                sample_rate = wf.getframerate()
                audio_data = wf.readframes(wf.getnframes())
                audio = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            # Use pydub for other formats
            try:
                from pydub import AudioSegment
                audio_segment = AudioSegment.from_file(audio_io)
                
                # Convert to mono 16kHz
                audio_segment = audio_segment.set_channels(1).set_frame_rate(16000)
                samples = np.array(audio_segment.get_array_of_samples())
                audio = samples.astype(np.float32) / 32768.0
                sample_rate = 16000
                
            except ImportError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only WAV files supported. Install pydub for other formats."
                )
                
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read audio file: {str(e)}"
        )
    
    # Parse options
    trans_mode = TranscriptionMode.BATCH if mode == "batch" else TranscriptionMode.REALTIME
    model = None
    if force_model and force_model != "auto":
        model = ASRModel(force_model)
    
    # Transcribe
    result = await asr_router.transcribe_async(
        audio=audio,
        sample_rate=sample_rate,
        mode=trans_mode,
        force_model=model
    )
    
    # Log
    await log_transcription(db, user.id if user else None, result)
    
    return {
        "filename": file.filename,
        "transcript": result.text,
        "language": result.language,
        "model_used": result.model_used,
        "duration_seconds": result.duration,
        "latency_ms": result.latency_ms,
        "success": result.success
    }


@router.get("/status", response_model=ASRStatusResponse)
async def get_asr_status(
    asr_router: ASRRouterService = Depends(get_asr_router)
):
    """
    Get ASR service status and model availability.
    
    Returns information about:
    - Whisper availability (API and local)
    - NeMo availability
    - Routing rules
    """
    status_info = asr_router.get_status()
    
    return ASRStatusResponse(
        status="online",
        whisper=status_info["whisper"],
        nemo=status_info["nemo"],
        routing_rules=status_info["routing_rules"]
    )


@router.get("/models")
async def get_available_models(
    asr_router: ASRRouterService = Depends(get_asr_router)
):
    """
    Get list of available ASR models.
    """
    return {
        "models": [
            {
                "name": "whisper",
                "description": "OpenAI Whisper - Multilingual, robust to noise",
                "languages": "100+ languages",
                "best_for": "Multilingual, noisy audio, longer content"
            },
            {
                "name": "nemo",
                "description": "NVIDIA NeMo Conformer CTC - Fast English ASR",
                "languages": "English",
                "best_for": "English, clean audio, low latency"
            }
        ],
        "routing": {
            "auto": "Automatically select based on language and audio quality",
            "rules": [
                "English + clean audio → NeMo",
                "English + noisy audio → Whisper",
                "Non-English → Whisper",
                "NeMo failure → Whisper fallback"
            ]
        }
    }


@router.get("/languages")
async def get_supported_languages():
    """
    Get supported languages for transcription.
    """
    return {
        "nemo_languages": ["en"],
        "whisper_languages": [
            "en", "es", "fr", "de", "it", "pt", "nl", "ru", "zh", "ja", 
            "ko", "ar", "hi", "ta", "te", "bn", "th", "vi", "id", "ms",
            "tr", "pl", "uk", "cs", "sv", "da", "no", "fi", "he", "el"
        ],
        "note": "Whisper supports 100+ languages. Listed are most common."
    }


# Export router
asr_router = router
