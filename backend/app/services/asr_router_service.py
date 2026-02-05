"""
ASR Router Service
==================
Smart routing between Whisper and NeMo ASR based on:
- Detected language
- Audio quality (clean vs noisy)
- Real-time vs batch request

Routing Rules:
- English + clean audio → NeMo (lower latency, high accuracy)
- Multilingual / noisy audio → Whisper (robust, multilingual)
- NeMo fallback → Whisper if NeMo fails
"""

import time
import asyncio
import threading
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import numpy as np

# Language detection
try:
    import fasttext
    FASTTEXT_AVAILABLE = True
except ImportError:
    FASTTEXT_AVAILABLE = False

# Import ASR services
from .asr_service import get_asr_service, ASRService, TranscriptionResult
from .nemo_asr_service import get_nemo_asr_service, NeMoASRService, NeMoTranscriptionResult
from .audio_processor import get_audio_processor


class ASRModel(str, Enum):
    """Available ASR models."""
    WHISPER = "whisper"
    NEMO = "nemo"
    AUTO = "auto"


class TranscriptionMode(str, Enum):
    """Transcription modes."""
    REALTIME = "realtime"
    BATCH = "batch"


@dataclass
class RouterTranscriptionResult:
    """Result from ASR Router."""
    text: str
    language: str
    language_confidence: float
    model_used: str
    confidence: float
    duration: float
    latency_ms: float
    audio_quality: str  # "clean", "noisy", "unknown"
    routing_reason: str
    success: bool = True
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ASRRouterService:
    """
    Smart ASR Router that selects between Whisper and NeMo.
    
    Routing Logic:
    1. Detect language (using Whisper's language detection or fastText)
    2. Assess audio quality (using VAD confidence, noise level)
    3. Select appropriate model:
       - English + clean + realtime → NeMo (fastest)
       - English + noisy → Whisper (more robust)
       - Non-English → Whisper (multilingual)
       - Batch processing → Either based on language
    """
    
    _instance = None
    _lock = threading.Lock()
    
    # Language routing
    NEMO_LANGUAGES = {"en", "english"}  # Languages NeMo handles well
    WHISPER_PREFERRED_NOISY = True  # Use Whisper for noisy audio
    
    # Audio quality thresholds
    VAD_CONFIDENCE_THRESHOLD = 0.7  # Above this = clean audio
    NOISE_LEVEL_THRESHOLD = 0.3  # Below this = clean audio
    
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
        
        self._initialized = True
        
        # Get service instances
        self.whisper_service = get_asr_service()
        self.nemo_service = get_nemo_asr_service()
        self.audio_processor = get_audio_processor()
        
        # FastText language detection model
        self.fasttext_model = None
        self._fasttext_loaded = False
        
        print("🔀 ASR Router Service initialized")
        print(f"   Whisper available: {self.whisper_service is not None}")
        print(f"   NeMo available: {self.nemo_service.is_available()}")
    
    def _load_fasttext(self) -> bool:
        """Load FastText language detection model."""
        if self._fasttext_loaded:
            return True
        
        if not FASTTEXT_AVAILABLE:
            return False
        
        try:
            # Download lid.176.ftz for language identification
            model_path = "lid.176.ftz"
            
            # Check if model exists, if not try to download
            import os
            if not os.path.exists(model_path):
                import urllib.request
                print("📥 Downloading FastText language model...")
                url = "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.ftz"
                urllib.request.urlretrieve(url, model_path)
            
            self.fasttext_model = fasttext.load_model(model_path)
            self._fasttext_loaded = True
            print("✅ FastText language model loaded")
            return True
            
        except Exception as e:
            print(f"⚠️ FastText language model not available: {e}")
            return False
    
    def detect_language(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        use_whisper: bool = True
    ) -> Tuple[str, float]:
        """
        Detect language from audio.
        
        Args:
            audio: Audio data
            sample_rate: Sample rate
            use_whisper: Use Whisper for detection (more accurate)
            
        Returns:
            Tuple of (language_code, confidence)
        """
        if use_whisper and self.whisper_service:
            try:
                lang, prob = self.whisper_service.detect_language(audio, sample_rate)
                return lang, prob
            except Exception as e:
                print(f"⚠️ Whisper language detection failed: {e}")
        
        # Fallback: assume English
        return "en", 0.5
    
    def assess_audio_quality(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000
    ) -> Tuple[str, float]:
        """
        Assess audio quality for routing decision.
        
        Returns:
            Tuple of (quality_label, confidence)
            quality_label: "clean", "noisy", "unknown"
        """
        try:
            # Use VAD to detect speech confidence
            vad = self.audio_processor.vad
            if vad and vad._model_loaded:
                is_speech, vad_confidence = vad.detect_speech(audio, sample_rate)
                
                if vad_confidence > self.VAD_CONFIDENCE_THRESHOLD:
                    return "clean", vad_confidence
                elif vad_confidence > 0.4:
                    return "noisy", vad_confidence
                else:
                    return "unknown", vad_confidence
            
            # Fallback: estimate from audio level
            rms = np.sqrt(np.mean(audio ** 2))
            if rms > 0.1:
                return "clean", 0.7
            elif rms > 0.01:
                return "noisy", 0.5
            else:
                return "unknown", 0.3
                
        except Exception as e:
            print(f"⚠️ Audio quality assessment failed: {e}")
            return "unknown", 0.5
    
    def select_model(
        self,
        language: str,
        audio_quality: str,
        mode: TranscriptionMode = TranscriptionMode.REALTIME,
        force_model: Optional[ASRModel] = None
    ) -> Tuple[ASRModel, str]:
        """
        Select the best ASR model based on conditions.
        
        Args:
            language: Detected language code
            audio_quality: "clean", "noisy", "unknown"
            mode: realtime or batch
            force_model: Force specific model
            
        Returns:
            Tuple of (selected_model, reason)
        """
        # If forced, use that model
        if force_model and force_model != ASRModel.AUTO:
            return force_model, f"Model forced to {force_model.value}"
        
        # Check NeMo availability
        nemo_available = self.nemo_service.is_available()
        
        # Routing logic
        is_english = language.lower() in self.NEMO_LANGUAGES
        is_clean = audio_quality == "clean"
        is_realtime = mode == TranscriptionMode.REALTIME
        
        # Decision tree
        if is_english and is_clean and nemo_available:
            return ASRModel.NEMO, "English + clean audio → NeMo (optimal)"
        
        elif is_english and not is_clean and nemo_available:
            if self.WHISPER_PREFERRED_NOISY:
                return ASRModel.WHISPER, "English + noisy audio → Whisper (robust)"
            else:
                return ASRModel.NEMO, "English audio → NeMo"
        
        elif not is_english:
            return ASRModel.WHISPER, f"Non-English ({language}) → Whisper (multilingual)"
        
        elif not nemo_available:
            return ASRModel.WHISPER, "NeMo unavailable → Whisper fallback"
        
        else:
            return ASRModel.WHISPER, "Default → Whisper"
    
    def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        mode: TranscriptionMode = TranscriptionMode.REALTIME,
        force_model: Optional[ASRModel] = None,
        detect_lang: bool = True
    ) -> RouterTranscriptionResult:
        """
        Transcribe audio with smart model selection.
        
        Args:
            audio: Audio data as numpy array
            sample_rate: Sample rate
            mode: realtime or batch
            force_model: Force specific model
            detect_lang: Whether to detect language first
            
        Returns:
            RouterTranscriptionResult with transcription and metadata
        """
        start_time = time.time()
        
        # Validate input
        if audio is None or len(audio) == 0:
            return RouterTranscriptionResult(
                text="",
                language="unknown",
                language_confidence=0.0,
                model_used="none",
                confidence=0.0,
                duration=0.0,
                latency_ms=0.0,
                audio_quality="unknown",
                routing_reason="Empty audio",
                success=False,
                error="Empty audio input"
            )
        
        # Step 1: Detect language
        if detect_lang:
            language, lang_confidence = self.detect_language(audio, sample_rate)
        else:
            language, lang_confidence = "en", 0.9
        
        # Step 2: Assess audio quality
        audio_quality, quality_confidence = self.assess_audio_quality(audio, sample_rate)
        
        # Step 3: Select model
        selected_model, routing_reason = self.select_model(
            language, audio_quality, mode, force_model
        )
        
        # Step 4: Transcribe with selected model
        duration = len(audio) / sample_rate
        
        try:
            if selected_model == ASRModel.NEMO:
                result = self._transcribe_nemo(audio, sample_rate)
                if not result.success:
                    # Fallback to Whisper
                    print(f"⚠️ NeMo failed, falling back to Whisper: {result.error}")
                    result = self._transcribe_whisper(audio, sample_rate, language)
                    routing_reason += " → Whisper fallback"
                    selected_model = ASRModel.WHISPER
            else:
                result = self._transcribe_whisper(audio, sample_rate, language)
            
            latency_ms = (time.time() - start_time) * 1000
            
            return RouterTranscriptionResult(
                text=result.get("text", ""),
                language=language,
                language_confidence=lang_confidence,
                model_used=selected_model.value,
                confidence=result.get("confidence", 1.0),
                duration=duration,
                latency_ms=latency_ms,
                audio_quality=audio_quality,
                routing_reason=routing_reason,
                success=result.get("success", True),
                error=result.get("error")
            )
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            return RouterTranscriptionResult(
                text="",
                language=language,
                language_confidence=lang_confidence,
                model_used=selected_model.value,
                confidence=0.0,
                duration=duration,
                latency_ms=latency_ms,
                audio_quality=audio_quality,
                routing_reason=routing_reason,
                success=False,
                error=str(e)
            )
    
    def _transcribe_nemo(
        self,
        audio: np.ndarray,
        sample_rate: int
    ) -> Dict[str, Any]:
        """Transcribe using NeMo."""
        result = self.nemo_service.transcribe(audio, sample_rate)
        return {
            "text": result.text,
            "confidence": result.confidence,
            "success": result.success,
            "error": result.error
        }
    
    def _transcribe_whisper(
        self,
        audio: np.ndarray,
        sample_rate: int,
        language: Optional[str] = None
    ) -> Dict[str, Any]:
        """Transcribe using Whisper."""
        result = self.whisper_service.transcribe(audio, sample_rate, language)
        return {
            "text": result.text,
            "confidence": result.language_probability if hasattr(result, 'language_probability') else 1.0,
            "success": result.success,
            "error": result.error if hasattr(result, 'error') else None
        }
    
    async def transcribe_async(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        mode: TranscriptionMode = TranscriptionMode.REALTIME,
        force_model: Optional[ASRModel] = None
    ) -> RouterTranscriptionResult:
        """Async version of transcribe."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.transcribe(audio, sample_rate, mode, force_model)
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Get router status and model availability."""
        return {
            "whisper": {
                "available": self.whisper_service is not None,
                "client": self.whisper_service.client is not None if self.whisper_service else False,
                "local_model": self.whisper_service.local_model is not None if self.whisper_service else False
            },
            "nemo": self.nemo_service.get_model_info() if self.nemo_service else {"available": False},
            "fasttext": self._fasttext_loaded,
            "routing_rules": {
                "nemo_languages": list(self.NEMO_LANGUAGES),
                "whisper_for_noisy": self.WHISPER_PREFERRED_NOISY,
                "vad_threshold": self.VAD_CONFIDENCE_THRESHOLD
            }
        }


# Singleton accessor
_router_service: Optional[ASRRouterService] = None


def get_asr_router() -> ASRRouterService:
    """Get the singleton ASR Router service."""
    global _router_service
    if _router_service is None:
        _router_service = ASRRouterService()
    return _router_service
