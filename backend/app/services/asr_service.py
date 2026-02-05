"""
ASR (Automatic Speech Recognition) Service
===========================================
This module provides speech-to-text transcription using OpenAI Whisper API.

Features:
- Automatic language detection
- High-quality transcription via OpenAI Whisper API
- Streaming transcription support
- Text normalization and cleanup
- Fallback to local Whisper models if API unavailable
"""

import os
import io
import tempfile
from typing import Optional, Dict, List, Tuple, Generator
from dataclasses import dataclass
import threading
import numpy as np

# OpenAI client for Whisper API
try:
    from openai import OpenAI
    OPENAI_API_AVAILABLE = True
except ImportError:
    OPENAI_API_AVAILABLE = False
    print("⚠️ OpenAI package not available. Install with: pip install openai")

# Audio processing
try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False
    print("⚠️ soundfile not available. Install with: pip install soundfile")

# Optional: Local Whisper fallback
try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False

try:
    import whisper
    LOCAL_WHISPER_AVAILABLE = True
except ImportError:
    LOCAL_WHISPER_AVAILABLE = False


@dataclass
class TranscriptionResult:
    """Result of speech-to-text transcription."""
    text: str
    language: str
    language_probability: float
    segments: List[Dict]
    duration: float
    is_final: bool = True
    success: bool = True
    error: Optional[str] = None


class ASRService:
    """
    Automatic Speech Recognition service using OpenAI Whisper API.
    
    Primary: OpenAI Whisper API (high quality, fast)
    Fallback: Local faster-whisper or openai-whisper (if API unavailable)
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.client = None
        self.local_model = None
        self.model_size = "whisper-1"  # OpenAI model name
        self._model_loaded = False
        self._initialized = True
        self._use_api = True  # Prefer API over local
        
        # Device selection for local fallback
        self.device = "cpu"
        self.compute_type = "int8"
        
        # Initialize OpenAI client
        self._init_openai_client()
        
        print(f"🎙️ ASR Service initialized")
        if self.client:
            print(f"   Backend: OpenAI Whisper API ✅")
        else:
            print(f"   Backend: {'faster-whisper' if FASTER_WHISPER_AVAILABLE else 'openai-whisper' if LOCAL_WHISPER_AVAILABLE else 'NONE'}")
    
    def _init_openai_client(self):
        """Initialize the OpenAI client with API key."""
        if not OPENAI_API_AVAILABLE:
            print("⚠️ OpenAI package not installed")
            return
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("⚠️ OPENAI_API_KEY not set in environment")
            return
        
        try:
            self.client = OpenAI(api_key=api_key)
            self._model_loaded = True
            print("✅ OpenAI Whisper API client initialized")
        except Exception as e:
            print(f"❌ Failed to initialize OpenAI client: {e}")
            self.client = None
    
    def load_model(self, model_size: Optional[str] = None) -> bool:
        """
        Load the ASR model.
        
        For API mode, this just verifies the client is ready.
        For local mode, this loads the Whisper model.
        """
        # API mode - already initialized
        if self.client and self._use_api:
            self._model_loaded = True
            return True
        
        # Local fallback
        model_size = model_size or "base"
        
        try:
            if FASTER_WHISPER_AVAILABLE:
                print(f"📥 Loading local Whisper model: {model_size}")
                self.local_model = WhisperModel(
                    model_size,
                    device=self.device,
                    compute_type=self.compute_type
                )
                self._model_loaded = True
                print(f"✅ Local Whisper model loaded: {model_size}")
                return True
            elif LOCAL_WHISPER_AVAILABLE:
                print(f"📥 Loading local Whisper model: {model_size}")
                self.local_model = whisper.load_model(model_size, device=self.device)
                self._model_loaded = True
                print(f"✅ Local Whisper model loaded: {model_size}")
                return True
            else:
                print("❌ No ASR backend available")
                return False
                
        except Exception as e:
            print(f"❌ Failed to load Whisper model: {e}")
            return False
    
    def _audio_to_file_bytes(self, audio: np.ndarray, sample_rate: int = 16000) -> bytes:
        """Convert numpy audio array to WAV file bytes."""
        if not SOUNDFILE_AVAILABLE:
            raise RuntimeError("soundfile package required for audio conversion")
        
        # Ensure float32
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)
        
        # Normalize if needed
        max_val = np.max(np.abs(audio))
        if max_val > 1.0:
            audio = audio / max_val
        
        # Write to bytes buffer
        buffer = io.BytesIO()
        sf.write(buffer, audio, sample_rate, format='WAV', subtype='PCM_16')
        buffer.seek(0)
        return buffer.read()
    
    def transcribe_api(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """
        Transcribe audio using OpenAI Whisper API.
        
        Args:
            audio: Audio data as numpy array (float32, mono)
            sample_rate: Sample rate of audio
            language: Optional language hint (ISO 639-1 code)
            
        Returns:
            TranscriptionResult with text and metadata
        """
        if not self.client:
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=len(audio) / sample_rate,
                is_final=True,
                success=False,
                error="OpenAI client not initialized"
            )
        
        try:
            duration = len(audio) / sample_rate
            
            # Convert audio to WAV bytes
            audio_bytes = self._audio_to_file_bytes(audio, sample_rate)
            
            # Create a temp file for the API (it requires a file-like object with name)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_file.write(audio_bytes)
                tmp_file_path = tmp_file.name
            
            try:
                # Call OpenAI Whisper API
                with open(tmp_file_path, "rb") as audio_file:
                    params = {
                        "model": "whisper-1",
                        "file": audio_file,
                        "response_format": "verbose_json"
                    }
                    
                    if language:
                        params["language"] = language
                    
                    response = self.client.audio.transcriptions.create(**params)
                
                # Parse response
                text = response.text if hasattr(response, 'text') else str(response)
                detected_lang = response.language if hasattr(response, 'language') else (language or "en")
                
                # Parse segments if available
                segments = []
                if hasattr(response, 'segments') and response.segments:
                    for seg in response.segments:
                        segments.append({
                            "start": seg.get('start', 0),
                            "end": seg.get('end', 0),
                            "text": seg.get('text', '').strip()
                        })
                
                return TranscriptionResult(
                    text=text.strip(),
                    language=detected_lang,
                    language_probability=1.0,
                    segments=segments,
                    duration=duration,
                    is_final=True,
                    success=True
                )
                
            finally:
                # Clean up temp file
                try:
                    os.unlink(tmp_file_path)
                except:
                    pass
                    
        except Exception as e:
            print(f"❌ OpenAI Whisper API error: {e}")
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=len(audio) / sample_rate,
                is_final=True,
                success=False,
                error=str(e)
            )
    
    def transcribe_local(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None,
        task: str = "transcribe"
    ) -> TranscriptionResult:
        """
        Transcribe audio using local Whisper model (fallback).
        """
        if not self.local_model:
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=len(audio) / sample_rate,
                is_final=True,
                success=False,
                error="Local model not loaded"
            )
        
        try:
            duration = len(audio) / sample_rate
            
            if FASTER_WHISPER_AVAILABLE and hasattr(self.local_model, 'transcribe'):
                segments_gen, info = self.local_model.transcribe(
                    audio,
                    task=task,
                    language=language,
                    beam_size=5,
                    vad_filter=True
                )
                
                segments = []
                text_parts = []
                
                for segment in segments_gen:
                    segments.append({
                        "start": segment.start,
                        "end": segment.end,
                        "text": segment.text.strip()
                    })
                    text_parts.append(segment.text.strip())
                
                return TranscriptionResult(
                    text=" ".join(text_parts),
                    language=info.language,
                    language_probability=info.language_probability,
                    segments=segments,
                    duration=duration,
                    is_final=True,
                    success=True
                )
            
            elif LOCAL_WHISPER_AVAILABLE:
                result = self.local_model.transcribe(
                    audio,
                    task=task,
                    language=language,
                    fp16=False
                )
                
                segments = [
                    {
                        "start": seg["start"],
                        "end": seg["end"],
                        "text": seg["text"].strip()
                    }
                    for seg in result.get("segments", [])
                ]
                
                return TranscriptionResult(
                    text=result["text"].strip(),
                    language=result.get("language", "en"),
                    language_probability=1.0,
                    segments=segments,
                    duration=duration,
                    is_final=True,
                    success=True
                )
            
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=duration,
                is_final=True,
                success=False,
                error="No local model available"
            )
            
        except Exception as e:
            print(f"❌ Local transcription error: {e}")
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=len(audio) / sample_rate,
                is_final=True,
                success=False,
                error=str(e)
            )
    
    def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None,
        task: str = "transcribe"
    ) -> TranscriptionResult:
        """
        Transcribe audio to text.
        
        Tries OpenAI API first, falls back to local model if needed.
        
        Args:
            audio: Audio data as numpy array (float32, mono, 16kHz)
            sample_rate: Sample rate of audio
            language: Optional language hint (auto-detect if None)
            task: "transcribe" or "translate" (to English)
            
        Returns:
            TranscriptionResult with text and metadata
        """
        # Try API first
        if self.client and self._use_api:
            result = self.transcribe_api(audio, sample_rate, language)
            if result.success:
                return result
            print(f"⚠️ API transcription failed: {result.error}. Trying local fallback...")
        
        # Fallback to local
        if self.local_model:
            return self.transcribe_local(audio, sample_rate, language, task)
        
        # Try to load local model
        if self.load_model():
            return self.transcribe_local(audio, sample_rate, language, task)
        
        return TranscriptionResult(
            text="",
            language="unknown",
            language_probability=0.0,
            segments=[],
            duration=len(audio) / sample_rate,
            is_final=True,
            success=False,
            error="No ASR backend available"
        )
    
    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """
        Transcribe audio from raw bytes (WAV format).
        
        Args:
            audio_bytes: Raw audio file bytes
            language: Optional language hint
            
        Returns:
            TranscriptionResult with text and metadata
        """
        if not self.client:
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=0.0,
                is_final=True,
                success=False,
                error="OpenAI client not initialized"
            )
        
        try:
            # Create temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_file.write(audio_bytes)
                tmp_file_path = tmp_file.name
            
            try:
                with open(tmp_file_path, "rb") as audio_file:
                    params = {
                        "model": "whisper-1",
                        "file": audio_file,
                        "response_format": "verbose_json"
                    }
                    
                    if language:
                        params["language"] = language
                    
                    response = self.client.audio.transcriptions.create(**params)
                
                text = response.text if hasattr(response, 'text') else str(response)
                detected_lang = response.language if hasattr(response, 'language') else (language or "en")
                duration = response.duration if hasattr(response, 'duration') else 0.0
                
                segments = []
                if hasattr(response, 'segments') and response.segments:
                    for seg in response.segments:
                        segments.append({
                            "start": seg.get('start', 0),
                            "end": seg.get('end', 0),
                            "text": seg.get('text', '').strip()
                        })
                
                return TranscriptionResult(
                    text=text.strip(),
                    language=detected_lang,
                    language_probability=1.0,
                    segments=segments,
                    duration=duration,
                    is_final=True,
                    success=True
                )
                
            finally:
                try:
                    os.unlink(tmp_file_path)
                except:
                    pass
                    
        except Exception as e:
            print(f"❌ Transcription error: {e}")
            return TranscriptionResult(
                text="",
                language="unknown",
                language_probability=0.0,
                segments=[],
                duration=0.0,
                is_final=True,
                success=False,
                error=str(e)
            )
    
    def detect_language(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000
    ) -> Tuple[str, float]:
        """
        Detect the language of the audio.
        
        Returns:
            Tuple of (language_code, probability)
        """
        # Transcribe a small portion to detect language
        audio_sample = audio[:30 * sample_rate] if len(audio) > 30 * sample_rate else audio
        
        result = self.transcribe(audio_sample, sample_rate)
        return result.language, result.language_probability
    
    def transcribe_stream(
        self,
        audio_chunks: Generator[np.ndarray, None, None],
        sample_rate: int = 16000,
        language: Optional[str] = None
    ) -> Generator[TranscriptionResult, None, None]:
        """
        Stream transcription from audio chunks.
        
        Yields partial results as audio is processed.
        """
        buffer = np.array([], dtype=np.float32)
        min_chunk_duration = 3.0  # Minimum 3 seconds for API call efficiency
        min_samples = int(min_chunk_duration * sample_rate)
        
        for chunk in audio_chunks:
            buffer = np.concatenate([buffer, chunk])
            
            if len(buffer) >= min_samples:
                result = self.transcribe(buffer, sample_rate, language)
                result.is_final = False
                yield result
                
                # Keep last 0.5 seconds for context overlap
                overlap_samples = int(0.5 * sample_rate)
                buffer = buffer[-overlap_samples:] if len(buffer) > overlap_samples else buffer
        
        # Final transcription
        if len(buffer) > 0:
            result = self.transcribe(buffer, sample_rate, language)
            result.is_final = True
            yield result


class TextNormalizer:
    """
    Text normalization and cleanup for ASR output.
    """
    
    def __init__(self):
        self.punctuation_rules = {
            " ,": ",",
            " .": ".",
            " ?": "?",
            " !": "!",
            "  ": " ",
        }
    
    def normalize(self, text: str) -> str:
        """Apply normalization rules to text."""
        text = text.strip()
        
        # Apply punctuation rules
        for pattern, replacement in self.punctuation_rules.items():
            text = text.replace(pattern, replacement)
        
        # Capitalize first letter
        if text:
            text = text[0].upper() + text[1:]
        
        return text
    
    def add_punctuation(self, text: str) -> str:
        """
        Add missing punctuation to text.
        
        This is a simple heuristic. For better results, 
        use a dedicated punctuation model.
        """
        text = text.strip()
        
        if text and text[-1] not in ".!?":
            text += "."
        
        return text


# Singleton accessors
_asr_service: Optional[ASRService] = None
_text_normalizer: Optional[TextNormalizer] = None


def get_asr_service() -> ASRService:
    """Get the singleton ASR service instance."""
    global _asr_service
    if _asr_service is None:
        _asr_service = ASRService()
    return _asr_service


def get_text_normalizer() -> TextNormalizer:
    """Get the singleton TextNormalizer instance."""
    global _text_normalizer
    if _text_normalizer is None:
        _text_normalizer = TextNormalizer()
    return _text_normalizer
