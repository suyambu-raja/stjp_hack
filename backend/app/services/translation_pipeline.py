"""
Real-Time Translation Pipeline
==============================
Orchestrates the complete audio translation pipeline:

Audio → VAD → ASR → Grammar → Translation → TTS

Supports both REST and WebSocket endpoints.
"""

import asyncio
import json
import time
from typing import Optional, Dict, Any, AsyncGenerator
from dataclasses import dataclass, asdict
import numpy as np

from fastapi import WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel, Field

# Import services
from .audio_processor import get_audio_processor, AudioChunk
from .asr_service import get_asr_service, get_text_normalizer, TranscriptionResult
from .grammar_service import get_grammar_service
from .nllb_translation_service import get_nllb_service, SUPPORTED_NLLB_LANGUAGES
from .tts_service import get_tts_service


# ============================================================================
# Request/Response Models
# ============================================================================

class TranslateTextRequest(BaseModel):
    """Request for text translation."""
    text: str = Field(..., min_length=1, max_length=5000)
    source_lang: str = Field(default="eng_Latn")
    target_lang: str = Field(default="tam_Taml")
    correct_grammar: bool = Field(default=True)


class TranslateTextResponse(BaseModel):
    """Response for text translation."""
    original_text: str
    corrected_text: Optional[str] = None
    translated_text: str
    source_lang: str
    target_lang: str
    processing_time_ms: float


class CorrectTextRequest(BaseModel):
    """Request for grammar correction."""
    text: str = Field(..., min_length=1, max_length=5000)


class CorrectTextResponse(BaseModel):
    """Response for grammar correction."""
    original_text: str
    corrected_text: str
    was_corrected: bool


class TTSRequest(BaseModel):
    """Request for TTS synthesis."""
    text: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(default="en")


class ASRRequest(BaseModel):
    """Request for ASR transcription."""
    language: Optional[str] = None
    detect_language: bool = Field(default=True)


# ============================================================================
# Pipeline Orchestrator
# ============================================================================

class TranslationPipeline:
    """
    Orchestrates the complete translation pipeline.
    
    Pipeline stages:
    1. Audio Processing (VAD, denoising)
    2. ASR (Speech-to-Text)
    3. Grammar Correction
    4. Translation (NLLB)
    5. TTS (Text-to-Speech)
    """
    
    def __init__(self):
        self.audio_processor = get_audio_processor()
        self.asr_service = get_asr_service()
        self.text_normalizer = get_text_normalizer()
        self.grammar_service = get_grammar_service()
        self.nllb_service = get_nllb_service()
        self.tts_service = get_tts_service()
        
        print("🔄 Translation Pipeline initialized")
    
    def translate_text(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        correct_grammar: bool = True
    ) -> TranslateTextResponse:
        """
        Translate text with optional grammar correction.
        """
        start_time = time.time()
        
        corrected_text = None
        text_to_translate = text.strip()
        
        # Grammar correction (for English input)
        if correct_grammar and source_lang.startswith("eng"):
            correction = self.grammar_service.correct_text(text_to_translate)
            if correction.was_corrected:
                corrected_text = correction.corrected_text
                text_to_translate = corrected_text
        
        # Translation
        result = self.nllb_service.translate(
            text_to_translate,
            source_lang,
            target_lang
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "Translation failed")
            )
        
        return TranslateTextResponse(
            original_text=text,
            corrected_text=corrected_text,
            translated_text=result["translated_text"],
            source_lang=source_lang,
            target_lang=target_lang,
            processing_time_ms=(time.time() - start_time) * 1000
        )
    
    def correct_text(self, text: str) -> CorrectTextResponse:
        """Correct grammar in text."""
        result = self.grammar_service.correct_text(text)
        
        return CorrectTextResponse(
            original_text=result.original_text,
            corrected_text=result.corrected_text,
            was_corrected=result.was_corrected
        )
    
    def transcribe_audio(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """Transcribe audio to text."""
        # Process audio
        processed = self.audio_processor.process_audio(
            audio, sample_rate,
            apply_vad=True,
            apply_noise_reduction=True
        )
        
        # Only transcribe if speech detected
        if not processed.is_speech:
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=processed.timestamp_end - processed.timestamp_start,
                is_final=True
            )
        
        # Transcribe
        result = self.asr_service.transcribe(
            processed.data,
            processed.sample_rate,
            language
        )
        
        # Normalize text
        if result.text:
            result.text = self.text_normalizer.normalize(result.text)
        
        return result
    
    async def process_audio_stream(
        self,
        websocket: WebSocket,
        source_lang: str = "eng_Latn",
        target_lang: str = "tam_Taml"
    ):
        """
        Process real-time audio stream via WebSocket.
        
        Receives: Raw PCM audio chunks (16kHz mono)
        Sends: JSON messages with transcription/translation
        """
        await websocket.accept()
        
        try:
            while True:
                # Receive audio chunk
                data = await websocket.receive_bytes()
                
                # Convert bytes to numpy
                audio = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                
                # Process through pipeline
                for chunk in self.audio_processor.process_stream(audio, 16000):
                    if not chunk.is_speech:
                        continue
                    
                    # Transcribe
                    transcription = self.asr_service.transcribe(
                        chunk.data,
                        chunk.sample_rate
                    )
                    
                    if not transcription.text:
                        print("DEBUG: ASR returned empty text")
                        continue
                        
                    print(f"DEBUG: ASR Text: {transcription.text}")
                    
                    # Translate
                    translation = self.nllb_service.translate(
                        transcription.text,
                        source_lang,
                        target_lang
                    )
                    
                    print(f"DEBUG: Translation: {translation.get('translated_text')}")
                    
                    # Send response
                    await websocket.send_json({
                        "type": "caption",
                        "original_text": transcription.text,
                        "translated_text": translation.get("translated_text", ""),
                        "language": transcription.language,
                        "timestamp": time.time()
                    })
                    
        except WebSocketDisconnect:
            print("WebSocket disconnected")
        except Exception as e:
            print(f"WebSocket error: {e}")
            await websocket.close(code=1011)
        finally:
            self.audio_processor.reset_stream()


# ============================================================================
# WebSocket Manager for Live Captioning
# ============================================================================

class ConnectionManager:
    """Manages WebSocket connections for live captioning."""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.pipeline = TranslationPipeline()
    
    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        print(f"Client connected: {client_id}")
    
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            print(f"Client disconnected: {client_id}")
    
    async def send_message(self, client_id: str, message: Dict):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_json(message)
    
    async def broadcast(self, message: Dict):
        for connection in self.active_connections.values():
            await connection.send_json(message)


# Global manager instance
connection_manager = ConnectionManager()


# ============================================================================
# Singleton accessor
# ============================================================================

_pipeline: Optional[TranslationPipeline] = None


def get_translation_pipeline() -> TranslationPipeline:
    """Get the singleton translation pipeline."""
    global _pipeline
    if _pipeline is None:
        _pipeline = TranslationPipeline()
    return _pipeline
