"""
TTS (Text-to-Speech) Synthesis Service
======================================
This module provides text-to-speech synthesis using Coqui TTS / XTTS.

Features:
- Multi-language synthesis
- Voice cloning capability
- Streaming audio output
- Multiple TTS backends
"""

import os
import io
import wave
import tempfile
from typing import Optional, Dict, List, Tuple, Union
from dataclasses import dataclass
from contextlib import nullcontext
import threading
import numpy as np

# PyTorch for inference optimization
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

# TTS libraries
try:
    from TTS.api import TTS
    COQUI_TTS_AVAILABLE = True
except ImportError:
    COQUI_TTS_AVAILABLE = False
    print("⚠️ Coqui TTS not available.")

# Edge-TTS (free Microsoft TTS)
try:
    import edge_tts
    import asyncio
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    print("⚠️ edge-tts not available.")


# Language to XTTS language code mapping
XTTS_LANGUAGE_MAP = {
    "en": "en",
    "es": "es", 
    "fr": "fr",
    "de": "de",
    "it": "it",
    "pt": "pt",
    "pl": "pl",
    "tr": "tr",
    "ru": "ru",
    "nl": "nl",
    "cs": "cs",
    "ar": "ar",
    "zh": "zh-cn",
    "ja": "ja",
    "ko": "ko",
    "hu": "hu",
    "hi": "hi",
}

# Edge-TTS voice mapping
EDGE_TTS_VOICES = {
    "en": "en-US-AriaNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
    "it": "it-IT-ElsaNeural",
    "pt": "pt-BR-FranciscaNeural",
    "ru": "ru-RU-SvetlanaNeural",
    "zh": "zh-CN-XiaoxiaoNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "hi": "hi-IN-SwaraNeural",
    "ar": "ar-SA-ZariyahNeural",
    "ta": "ta-IN-PallaviNeural",
    "te": "te-IN-ShrutiNeural",
}


@dataclass
class SynthesisResult:
    """Result of TTS synthesis."""
    audio: np.ndarray
    sample_rate: int
    duration: float
    language: str
    voice: str


class TTSService:
    """
    Text-to-Speech synthesis service.
    
    Supports multiple backends:
    - Coqui TTS / XTTS-v2 (high quality, voice cloning)
    - Edge-TTS (free, fast, many languages)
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
            
        self.model = None
        self._model_loaded = False
        self._initialized = True
        self._use_xtts = COQUI_TTS_AVAILABLE
        self._use_edge = EDGE_TTS_AVAILABLE
        
        # Default settings
        self.default_sample_rate = 22050
        self.speaker_wav = None  # For voice cloning
        
        print(f"🔊 TTS Service initialized")
        print(f"   Backends: XTTS={'✅' if self._use_xtts else '❌'}, Edge-TTS={'✅' if self._use_edge else '❌'}")
    
    def load_model(self, model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2") -> bool:
        """
        Load the TTS model.
        
        Args:
            model_name: Name of the TTS model to load
        """
        if self._model_loaded:
            return True
        
        if not self._use_xtts:
            print("⚠️ XTTS not available, will use Edge-TTS fallback")
            return self._use_edge
        
        try:
            print(f"📥 Loading TTS model: {model_name}")
            print("   This may take a few minutes on first run...")
            
            self.model = TTS(model_name=model_name)
            
            # Move to CPU
            self.model.to("cpu")
            
            self._model_loaded = True
            print(f"✅ TTS model loaded")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load TTS model: {e}")
            print("   Falling back to Edge-TTS")
            self._use_xtts = False
            return self._use_edge
    
    def set_speaker_reference(self, audio_path: str) -> bool:
        """
        Set reference audio for voice cloning.
        
        Args:
            audio_path: Path to reference audio file (WAV, 3-10 seconds ideal)
        """
        if os.path.exists(audio_path):
            self.speaker_wav = audio_path
            print(f"✅ Speaker reference set: {audio_path}")
            return True
        else:
            print(f"❌ Speaker reference file not found: {audio_path}")
            return False
    
    async def _synthesize_edge_tts(
        self,
        text: str,
        language: str = "en",
        voice: Optional[str] = None
    ) -> Tuple[np.ndarray, int]:
        """Synthesize using Edge-TTS (async)."""
        voice = voice or EDGE_TTS_VOICES.get(language, "en-US-AriaNeural")
        
        communicate = edge_tts.Communicate(text, voice)
        
        # Collect audio chunks
        audio_data = io.BytesIO()
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data.write(chunk["data"])
        
        # Convert MP3 to numpy (Edge-TTS outputs MP3)
        audio_data.seek(0)
        
        # Use pydub for MP3 decoding if available
        try:
            from pydub import AudioSegment
            audio_segment = AudioSegment.from_mp3(audio_data)
            samples = np.array(audio_segment.get_array_of_samples())
            
            # Convert to float32
            if audio_segment.sample_width == 2:
                samples = samples.astype(np.float32) / 32768.0
            
            return samples, audio_segment.frame_rate
            
        except ImportError:
            print("⚠️ pydub not available for MP3 decoding")
            return np.array([], dtype=np.float32), 22050
    
    def synthesize_edge_tts_sync(
        self,
        text: str,
        language: str = "en", 
        voice: Optional[str] = None
    ) -> Tuple[np.ndarray, int]:
        """Synchronous wrapper for Edge-TTS."""
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(
            self._synthesize_edge_tts(text, language, voice)
        )
    
    def synthesize(
        self,
        text: str,
        language: str = "en",
        speaker_wav: Optional[str] = None,
        voice: Optional[str] = None
    ) -> SynthesisResult:
        """
        Synthesize speech from text.
        
        Args:
            text: Text to synthesize
            language: Target language code
            speaker_wav: Optional path to reference audio for voice cloning
            voice: Optional voice name (for Edge-TTS)
            
        Returns:
            SynthesisResult with audio data
        """
        if not text or not text.strip():
            return SynthesisResult(
                audio=np.array([], dtype=np.float32),
                sample_rate=self.default_sample_rate,
                duration=0.0,
                language=language,
                voice="none"
            )
        
        # Try XTTS first
        if self._use_xtts and (self._model_loaded or self.load_model()):
            try:
                xtts_lang = XTTS_LANGUAGE_MAP.get(language, "en")
                ref_wav = speaker_wav or self.speaker_wav
                
                # Use torch.no_grad() for inference efficiency (reduces memory usage)
                inference_context = torch.no_grad() if TORCH_AVAILABLE else nullcontext()
                
                with inference_context:
                    # Generate audio
                    if ref_wav and os.path.exists(ref_wav):
                        # Voice cloning mode
                        wav = self.model.tts(
                            text=text,
                            language=xtts_lang,
                            speaker_wav=ref_wav
                        )
                    else:
                        # Use default speaker
                        wav = self.model.tts(
                            text=text,
                            language=xtts_lang
                        )
                
                audio = np.array(wav, dtype=np.float32)
                sample_rate = self.model.synthesizer.output_sample_rate
                
                return SynthesisResult(
                    audio=audio,
                    sample_rate=sample_rate,
                    duration=len(audio) / sample_rate,
                    language=language,
                    voice="xtts-v2"
                )
                
            except Exception as e:
                print(f"⚠️ XTTS synthesis failed: {e}")
                # Fall through to Edge-TTS
        
        # Fallback to Edge-TTS
        if self._use_edge:
            try:
                audio, sample_rate = self.synthesize_edge_tts_sync(text, language, voice)
                
                voice_name = voice or EDGE_TTS_VOICES.get(language, "en-US-AriaNeural")
                
                return SynthesisResult(
                    audio=audio,
                    sample_rate=sample_rate,
                    duration=len(audio) / sample_rate if len(audio) > 0 else 0.0,
                    language=language,
                    voice=voice_name
                )
                
            except Exception as e:
                print(f"❌ Edge-TTS synthesis failed: {e}")
        
        # No TTS available
        print("❌ No TTS backend available")
        return SynthesisResult(
            audio=np.array([], dtype=np.float32),
            sample_rate=self.default_sample_rate,
            duration=0.0,
            language=language,
            voice="none"
        )
    
    def synthesize_to_file(
        self,
        text: str,
        output_path: str,
        language: str = "en",
        speaker_wav: Optional[str] = None
    ) -> bool:
        """
        Synthesize speech and save to file.
        
        Args:
            text: Text to synthesize
            output_path: Path to save audio file (WAV)
            language: Target language code
            speaker_wav: Optional reference audio for voice cloning
            
        Returns:
            True if successful
        """
        result = self.synthesize(text, language, speaker_wav)
        
        if len(result.audio) == 0:
            return False
        
        try:
            # Convert to int16 for WAV
            audio_int16 = (result.audio * 32767).astype(np.int16)
            
            with wave.open(output_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(result.sample_rate)
                wf.writeframes(audio_int16.tobytes())
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to save audio: {e}")
            return False
    
    def get_available_languages(self) -> List[str]:
        """Get list of supported languages."""
        if self._use_xtts:
            return list(XTTS_LANGUAGE_MAP.keys())
        elif self._use_edge:
            return list(EDGE_TTS_VOICES.keys())
        return []
    
    def get_available_voices(self, language: str = "en") -> List[str]:
        """Get available voices for a language."""
        if self._use_edge:
            voice = EDGE_TTS_VOICES.get(language)
            return [voice] if voice else []
        return ["default"]


# Singleton accessor
_tts_service: Optional[TTSService] = None


def get_tts_service() -> TTSService:
    """Get the singleton TTS service instance."""
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service
