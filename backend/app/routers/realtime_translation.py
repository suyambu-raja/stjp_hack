"""
Real-Time Translation API Router
=================================
Exposes REST and WebSocket endpoints for the EchoLive translation pipeline.

Endpoints:
- POST /api/translate - Text translation
- POST /api/correct-text - Grammar correction
- POST /api/tts - Text-to-speech
- POST /api/asr - Audio transcription
- POST /api/analyze-image - MediaPipe detection
- WS /ws/live-captioning - Real-time audio translation
"""

import base64
import io
import time
from typing import Optional
import numpy as np

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# Import services
from app.services.translation_pipeline import (
    get_translation_pipeline,
    TranslateTextRequest,
    TranslateTextResponse,
    CorrectTextRequest,
    CorrectTextResponse,
    TTSRequest,
    connection_manager
)
from app.services.mediapipe_service import get_mediapipe_service, DetectionType
from app.services.nllb_translation_service import SUPPORTED_NLLB_LANGUAGES


# Create router
router = APIRouter(prefix="/api", tags=["Real-Time Translation"])


# ============================================================================
# Text Translation Endpoints
# ============================================================================

@router.post("/translate", response_model=TranslateTextResponse)
async def translate_text(request: TranslateTextRequest):
    """
    Translate text from source to target language.
    
    Supports 56+ languages via NLLB-200.
    Optionally applies grammar correction for English input.
    """
    pipeline = get_translation_pipeline()
    
    try:
        return pipeline.translate_text(
            text=request.text,
            source_lang=request.source_lang,
            target_lang=request.target_lang,
            correct_grammar=request.correct_grammar
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/correct-text", response_model=CorrectTextResponse)
async def correct_text(request: CorrectTextRequest):
    """
    Correct grammar and spelling in text.
    
    Uses T5-base grammar correction model.
    """
    pipeline = get_translation_pipeline()
    
    try:
        return pipeline.correct_text(request.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/languages")
async def get_supported_languages():
    """Get list of supported languages for translation."""
    return {
        "languages": SUPPORTED_NLLB_LANGUAGES,
        "count": len(SUPPORTED_NLLB_LANGUAGES)
    }


# ============================================================================
# TTS Endpoints
# ============================================================================

class TTSResponse(BaseModel):
    """TTS response with base64 audio."""
    audio_base64: str
    sample_rate: int
    duration: float
    language: str
    voice: str


@router.post("/tts")
async def text_to_speech(request: TTSRequest):
    """
    Convert text to speech.
    
    Uses XTTS-v2 or Edge-TTS fallback.
    Returns WAV audio as base64.
    """
    from app.services.tts_service import get_tts_service
    
    tts = get_tts_service()
    
    try:
        result = tts.synthesize(
            text=request.text,
            language=request.language
        )
        
        if len(result.audio) == 0:
            raise HTTPException(status_code=500, detail="TTS synthesis failed")
        
        # Convert to WAV bytes
        from app.services.audio_processor import get_audio_processor
        processor = get_audio_processor()
        audio_bytes = processor.audio_to_bytes(result.audio, result.sample_rate)
        
        return TTSResponse(
            audio_base64=base64.b64encode(audio_bytes).decode(),
            sample_rate=result.sample_rate,
            duration=result.duration,
            language=result.language,
            voice=result.voice
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tts/stream")
async def text_to_speech_stream(request: TTSRequest):
    """
    Stream TTS audio directly.
    
    Returns audio/wav stream.
    """
    from app.services.tts_service import get_tts_service
    from app.services.audio_processor import get_audio_processor
    
    tts = get_tts_service()
    processor = get_audio_processor()
    
    result = tts.synthesize(text=request.text, language=request.language)
    
    if len(result.audio) == 0:
        raise HTTPException(status_code=500, detail="TTS synthesis failed")
    
    audio_bytes = processor.audio_to_bytes(result.audio, result.sample_rate)
    
    return StreamingResponse(
        io.BytesIO(audio_bytes),
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=speech.wav"}
    )


# ============================================================================
# ASR Endpoints
# ============================================================================

class ASRResponse(BaseModel):
    """ASR transcription response."""
    text: str
    language: str
    language_probability: float
    duration: float
    segments: list


@router.post("/asr", response_model=ASRResponse)
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(None)
):
    """
    Transcribe audio file to text.
    
    Accepts WAV files (16kHz mono preferred).
    Uses Whisper for transcription.
    """
    from app.services.audio_processor import get_audio_processor
    from app.services.asr_service import get_asr_service
    
    processor = get_audio_processor()
    asr = get_asr_service()
    
    try:
        # Read audio file
        audio_bytes = await audio.read()
        
        # Decode WAV
        audio_array, sample_rate = processor.bytes_to_audio(audio_bytes)
        
        # Transcribe
        result = asr.transcribe(
            audio_array,
            sample_rate,
            language=language
        )
        
        return ASRResponse(
            text=result.text,
            language=result.language,
            language_probability=result.language_probability,
            duration=result.duration,
            segments=result.segments
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# MediaPipe Endpoints
# ============================================================================

class MediaPipeResponse(BaseModel):
    """MediaPipe detection response."""
    detection_type: str
    detections: list
    image_width: int
    image_height: int
    processing_time_ms: float
    success: bool
    error: Optional[str] = None


@router.post("/analyze-image", response_model=MediaPipeResponse)
async def analyze_image(
    image: UploadFile = File(...),
    detection_type: str = Form("face")
):
    """
    Analyze image using MediaPipe.
    
    Supported detection types:
    - face: Face detection with bounding boxes
    - face_mesh: 468 facial landmarks
    - hands: Hand detection with landmarks
    - pose: Body pose estimation
    """
    mp_service = get_mediapipe_service()
    
    # Validate detection type
    try:
        det_type = DetectionType(detection_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid detection type. Supported: {[d.value for d in DetectionType]}"
        )
    
    try:
        # Read image
        image_bytes = await image.read()
        
        # Analyze
        result = mp_service.analyze(image_bytes, det_type)
        
        return MediaPipeResponse(
            detection_type=result.detection_type.value,
            detections=result.detections,
            image_width=result.image_width,
            image_height=result.image_height,
            processing_time_ms=result.processing_time_ms,
            success=result.success,
            error=result.error
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-frame", response_model=MediaPipeResponse)
async def analyze_frame(
    image_base64: str = Form(...),
    detection_type: str = Form("face")
):
    """
    Analyze base64-encoded image frame.
    
    For real-time video processing.
    """
    mp_service = get_mediapipe_service()
    
    try:
        det_type = DetectionType(detection_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid detection type. Supported: {[d.value for d in DetectionType]}"
        )
    
    try:
        result = mp_service.analyze(image_base64, det_type)
        
        return MediaPipeResponse(
            detection_type=result.detection_type.value,
            detections=result.detections,
            image_width=result.image_width,
            image_height=result.image_height,
            processing_time_ms=result.processing_time_ms,
            success=result.success,
            error=result.error
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Emotion Recognition Endpoints
# ============================================================================

class EmotionResponse(BaseModel):
    """Emotion recognition response."""
    emotion: str
    confidence: float
    all_emotions: dict
    duration: float
    success: bool
    error: Optional[str] = None


@router.post("/analyze-emotion", response_model=EmotionResponse)
async def analyze_emotion(
    audio: UploadFile = File(...)
):
    """
    Analyze emotion in audio using SpeechBrain.
    
    Accepts WAV audio files (16kHz mono preferred).
    Returns detected emotion (angry, happy, neutral, sad) with confidence.
    
    Example response:
    ```json
    {
        "emotion": "happy",
        "confidence": 0.87,
        "all_emotions": {"angry": 0.05, "happy": 0.87, "neutral": 0.06, "sad": 0.02},
        "duration": 3.5,
        "success": true
    }
    ```
    """
    from app.services.speechbrain_service import get_emotion_service
    
    emotion_service = get_emotion_service()
    
    try:
        # Read audio file
        audio_bytes = await audio.read()
        
        # Analyze emotion
        result = emotion_service.analyze_emotion_from_bytes(audio_bytes)
        
        return EmotionResponse(
            emotion=result.emotion,
            confidence=result.confidence,
            all_emotions=result.all_emotions,
            duration=result.duration,
            success=result.success,
            error=result.error
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# WebSocket Endpoints
# ============================================================================

@router.websocket("/ws/live-captioning")
async def websocket_live_captioning(
    websocket: WebSocket,
    source_lang: str = "eng_Latn",
    target_lang: str = "tam_Taml"
):
    """
    WebSocket endpoint for real-time audio captioning and translation.
    
    Protocol:
    1. Client sends raw PCM audio chunks (16kHz, 16-bit, mono)
    2. Server responds with JSON captions:
       {
         "type": "caption",
         "original_text": "...",
         "translated_text": "...",
         "language": "en",
         "timestamp": 1234567890.123
       }
    """
    pipeline = get_translation_pipeline()
    await pipeline.process_audio_stream(websocket, source_lang, target_lang)


@router.websocket("/ws/signaling")
async def websocket_signaling(websocket: WebSocket):
    """
    WebSocket endpoint for WebRTC signaling.
    
    Handles:
    - SDP offer/answer exchange
    - ICE candidate exchange
    - Room join/leave
    
    Message format:
    {
      "type": "offer|answer|ice_candidate|join_room|leave_room",
      "payload": {...}
    }
    """
    client_id = str(id(websocket))
    
    await connection_manager.connect(websocket, client_id)
    
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            payload = data.get("payload", {})
            
            if msg_type == "offer":
                # In a full implementation, forward to peer
                await connection_manager.send_message(client_id, {
                    "type": "offer_received",
                    "payload": payload
                })
                
            elif msg_type == "answer":
                await connection_manager.send_message(client_id, {
                    "type": "answer_received",
                    "payload": payload
                })
                
            elif msg_type == "ice_candidate":
                await connection_manager.send_message(client_id, {
                    "type": "ice_candidate_received",
                    "payload": payload
                })
                
            elif msg_type == "join_room":
                room_name = payload.get("room")
                await connection_manager.send_message(client_id, {
                    "type": "room_joined",
                    "room": room_name
                })
                
            elif msg_type == "leave_room":
                await connection_manager.send_message(client_id, {
                    "type": "room_left"
                })
                
            else:
                await connection_manager.send_message(client_id, {
                    "type": "error",
                    "message": f"Unknown message type: {msg_type}"
                })
                
    except WebSocketDisconnect:
        connection_manager.disconnect(client_id)
    except Exception as e:
        print(f"Signaling error: {e}")
        connection_manager.disconnect(client_id)
