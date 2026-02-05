"""
NeMo ASR Service
================
NVIDIA NeMo-based ASR for high-quality English transcription.

Model: stt_en_conformer_ctc_large
- Optimized for English
- Low latency
- High accuracy on clean audio
- GPU accelerated
"""

import os
import io
import wave
import tempfile
import threading
import time
from typing import Optional, Dict, List, Tuple, Any
from dataclasses import dataclass
import numpy as np

# PyTorch
try:
    import torch
    import torchaudio
    TORCH_AVAILABLE = True
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
except ImportError:
    TORCH_AVAILABLE = False
    DEVICE = "cpu"
    print("⚠️ PyTorch not available. NeMo ASR disabled.")

# NeMo ASR
NEMO_AVAILABLE = False
nemo_asr = None

def _load_nemo():
    """Lazy load NeMo to avoid startup import issues."""
    global NEMO_AVAILABLE, nemo_asr
    if NEMO_AVAILABLE:
        return True
    try:
        import nemo.collections.asr as nemo_asr_module
        nemo_asr = nemo_asr_module
        NEMO_AVAILABLE = True
        return True
    except ImportError as e:
        print(f"⚠️ NeMo ASR not available: {e}")
        print("   Install with: pip install nemo_toolkit[asr]")
        return False
    except Exception as e:
        print(f"⚠️ NeMo ASR import error: {e}")
        return False


@dataclass
class NeMoTranscriptionResult:
    """Result of NeMo ASR transcription."""
    text: str
    language: str = "en"
    confidence: float = 1.0
    duration: float = 0.0
    latency_ms: float = 0.0
    model_used: str = "nemo_conformer_ctc"
    success: bool = True
    error: Optional[str] = None


class NeMoASRService:
    """
    NeMo ASR Service using Conformer CTC model.
    
    Optimized for:
    - English transcription
    - Clean audio
    - Low latency real-time processing
    - GPU acceleration
    """
    
    _instance = None
    _lock = threading.Lock()
    
    # Available NeMo models
    MODELS = {
        "english_large": "stt_en_conformer_ctc_large",
        "english_medium": "stt_en_conformer_ctc_medium",
        "english_small": "stt_en_conformer_ctc_small",
        "multilingual": "stt_multilingual_fastconformer_hybrid_large_pc"
    }
    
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
        self._model_name = None
        self._initialized = True
        self.device = DEVICE
        
        print(f"🎙️ NeMo ASR Service initialized (device: {self.device})")
    
    def load_model(self, model_key: str = "english_large") -> bool:
        """
        Load NeMo ASR model.
        
        Args:
            model_key: Key from MODELS dict or full model name
        """
        if self._model_loaded and self._model_name == model_key:
            return True
        
        if not TORCH_AVAILABLE:
            print("❌ PyTorch not available, cannot load NeMo")
            return False
        
        if not _load_nemo():
            print("❌ NeMo not available")
            return False
        
        try:
            model_name = self.MODELS.get(model_key, model_key)
            print(f"📥 Loading NeMo ASR model: {model_name}")
            print(f"   Device: {self.device}")
            print("   This may take a few minutes on first run...")
            
            # Load pretrained model
            self.model = nemo_asr.models.EncDecCTCModel.from_pretrained(
                model_name=model_name
            )
            
            # Move to device
            self.model = self.model.to(self.device)
            self.model.eval()
            
            # Enable inference mode optimizations
            if hasattr(self.model, 'freeze'):
                self.model.freeze()
            
            self._model_loaded = True
            self._model_name = model_key
            print(f"✅ NeMo ASR model loaded: {model_name}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load NeMo model: {e}")
            self._model_loaded = False
            return False
    
    def _audio_to_file(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """Convert numpy audio to temporary WAV file for NeMo."""
        # Create temp file
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        # Ensure audio is int16
        if audio.dtype == np.float32 or audio.dtype == np.float64:
            audio = (audio * 32767).astype(np.int16)
        
        # Write WAV
        with wave.open(temp_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(audio.tobytes())
        
        return temp_path
    
    def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000
    ) -> NeMoTranscriptionResult:
        """
        Transcribe audio using NeMo Conformer CTC.
        
        Args:
            audio: Audio data as numpy array (float32 or int16)
            sample_rate: Sample rate of audio
            
        Returns:
            NeMoTranscriptionResult with transcription
        """
        start_time = time.time()
        
        # Validate input
        if audio is None or len(audio) == 0:
            return NeMoTranscriptionResult(
                text="",
                success=False,
                error="Empty audio input"
            )
        
        # Ensure model is loaded
        if not self._model_loaded:
            if not self.load_model():
                return NeMoTranscriptionResult(
                    text="",
                    success=False,
                    error="Failed to load NeMo model"
                )
        
        temp_path = None
        try:
            # Convert audio to temp file (NeMo expects file paths)
            temp_path = self._audio_to_file(audio, sample_rate)
            
            # Calculate duration
            duration = len(audio) / sample_rate
            
            # Transcribe
            with torch.no_grad():
                transcriptions = self.model.transcribe([temp_path])
            
            # Get result
            text = transcriptions[0] if transcriptions else ""
            
            latency_ms = (time.time() - start_time) * 1000
            
            return NeMoTranscriptionResult(
                text=text.strip(),
                language="en",
                confidence=1.0,  # CTC doesn't provide confidence directly
                duration=duration,
                latency_ms=latency_ms,
                model_used=f"nemo_{self._model_name}",
                success=True
            )
            
        except torch.cuda.OutOfMemoryError:
            print("❌ NeMo GPU OOM - trying to recover")
            torch.cuda.empty_cache()
            return NeMoTranscriptionResult(
                text="",
                success=False,
                error="GPU out of memory"
            )
            
        except Exception as e:
            print(f"❌ NeMo transcription error: {e}")
            return NeMoTranscriptionResult(
                text="",
                success=False,
                error=str(e)
            )
            
        finally:
            # Cleanup temp file
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass
    
    def transcribe_file(self, file_path: str) -> NeMoTranscriptionResult:
        """
        Transcribe audio from file.
        
        Args:
            file_path: Path to audio file (WAV, MP3, etc.)
            
        Returns:
            NeMoTranscriptionResult
        """
        start_time = time.time()
        
        if not os.path.exists(file_path):
            return NeMoTranscriptionResult(
                text="",
                success=False,
                error=f"File not found: {file_path}"
            )
        
        if not self._model_loaded:
            if not self.load_model():
                return NeMoTranscriptionResult(
                    text="",
                    success=False,
                    error="Failed to load NeMo model"
                )
        
        try:
            # Get audio duration
            audio, sr = torchaudio.load(file_path)
            duration = audio.shape[1] / sr
            
            # Transcribe
            with torch.no_grad():
                transcriptions = self.model.transcribe([file_path])
            
            text = transcriptions[0] if transcriptions else ""
            
            latency_ms = (time.time() - start_time) * 1000
            
            return NeMoTranscriptionResult(
                text=text.strip(),
                language="en",
                confidence=1.0,
                duration=duration,
                latency_ms=latency_ms,
                model_used=f"nemo_{self._model_name}",
                success=True
            )
            
        except Exception as e:
            print(f"❌ NeMo file transcription error: {e}")
            return NeMoTranscriptionResult(
                text="",
                success=False,
                error=str(e)
            )
    
    def is_available(self) -> bool:
        """Check if NeMo ASR is available."""
        return TORCH_AVAILABLE and NEMO_AVAILABLE and self._model_loaded
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about loaded model."""
        return {
            "available": self.is_available(),
            "model_name": self._model_name,
            "device": self.device,
            "model_loaded": self._model_loaded
        }


# Singleton accessor
_nemo_service: Optional[NeMoASRService] = None


def get_nemo_asr_service() -> NeMoASRService:
    """Get the singleton NeMo ASR service."""
    global _nemo_service
    if _nemo_service is None:
        _nemo_service = NeMoASRService()
    return _nemo_service
