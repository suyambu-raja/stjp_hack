"""
SpeechBrain Emotion Recognition Service
=======================================
Emotion detection from audio using SpeechBrain pretrained models.

Model: speechbrain/emotion-recognition-wav2vec2-IEMOCAP
- Open source, runs locally
- No API keys required
- CPU-compatible

Emotions: angry, happy, neutral, sad
"""

import threading
import io
from typing import Optional, Dict, List
from dataclasses import dataclass
import numpy as np

# Check for torch/torchaudio
TORCH_AVAILABLE = False
SPEECHBRAIN_AVAILABLE = False
torch = None
torchaudio = None
EncoderClassifier = None

try:
    import torch as _torch
    torch = _torch
    
    import torchaudio as _torchaudio
    torchaudio = _torchaudio
    
    # Fix for torchaudio compatibility (list_audio_backends removed in newer versions)
    if not hasattr(torchaudio, 'list_audio_backends'):
        torchaudio.list_audio_backends = lambda: ['soundfile']
    
    TORCH_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ torch/torchaudio not available: {e}")

# Lazy load SpeechBrain only when needed (to avoid import errors at startup)
def _load_speechbrain():
    """Lazy load SpeechBrain to avoid startup import errors."""
    global SPEECHBRAIN_AVAILABLE, EncoderClassifier
    
    if EncoderClassifier is not None:
        return SPEECHBRAIN_AVAILABLE
    
    try:
        # Patch torchaudio before importing speechbrain
        if TORCH_AVAILABLE and torchaudio is not None:
            if not hasattr(torchaudio, 'list_audio_backends'):
                torchaudio.list_audio_backends = lambda: ['soundfile']
        
        from speechbrain.inference.classifiers import EncoderClassifier as EC
        EncoderClassifier = EC
        SPEECHBRAIN_AVAILABLE = True
        print("✅ SpeechBrain loaded successfully")
    except Exception as e:
        print(f"⚠️ SpeechBrain not available: {e}")
        SPEECHBRAIN_AVAILABLE = False
    
    return SPEECHBRAIN_AVAILABLE



@dataclass
class EmotionResult:
    """Result of emotion recognition."""
    emotion: str
    confidence: float
    all_emotions: Dict[str, float]
    duration: float
    success: bool = True
    error: Optional[str] = None


class EmotionRecognitionService:
    """
    Emotion recognition service using SpeechBrain.
    
    Uses the wav2vec2-based emotion recognition model trained on IEMOCAP.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    # Configuration
    MODEL_SOURCE = "speechbrain/emotion-recognition-wav2vec2-IEMOCAP"
    SAMPLE_RATE = 16000  # Required sample rate for wav2vec2
    
    # Emotion labels from IEMOCAP
    EMOTION_LABELS = ["angry", "happy", "neutral", "sad"]
    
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
        self.device = "cuda" if TORCH_AVAILABLE and torch is not None and torch.cuda.is_available() else "cpu"
        
        print(f"🎭 Emotion Recognition Service initialized (device: {self.device})")
    
    def load_model(self) -> bool:
        """
        Load the SpeechBrain emotion recognition model.
        
        The model is loaded once and cached for all requests.
        """
        if self._model_loaded:
            return True
        
        # Lazy load SpeechBrain
        if not _load_speechbrain() or not TORCH_AVAILABLE:
            print("❌ Cannot load emotion model: SpeechBrain/torch not available")
            return False
        
        try:
            print(f"📥 Loading emotion recognition model: {self.MODEL_SOURCE}")
            print("   This may take a few minutes on first run...")
            
            # Load pretrained model
            self.model = EncoderClassifier.from_hparams(
                source=self.MODEL_SOURCE,
                savedir="models/emotion_recognition",
                run_opts={"device": self.device}
            )
            
            self._model_loaded = True
            print("✅ Emotion recognition model loaded")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load emotion model: {e}")
            self._model_loaded = False
            return False
    
    def preprocess_audio(
        self,
        audio: np.ndarray,
        sample_rate: int
    ) -> torch.Tensor:
        """
        Preprocess audio for the emotion model.
        
        Args:
            audio: Audio data as numpy array
            sample_rate: Original sample rate
            
        Returns:
            Preprocessed torch tensor
        """
        # Convert to torch tensor
        if audio.dtype == np.int16:
            audio = audio.astype(np.float32) / 32768.0
        elif audio.dtype == np.int32:
            audio = audio.astype(np.float32) / 2147483648.0
        
        audio_tensor = torch.from_numpy(audio).float()
        
        # Ensure mono
        if audio_tensor.dim() > 1:
            audio_tensor = audio_tensor.mean(dim=0)
        
        # Resample if needed
        if sample_rate != self.SAMPLE_RATE:
            audio_tensor = torchaudio.functional.resample(
                audio_tensor,
                orig_freq=sample_rate,
                new_freq=self.SAMPLE_RATE
            )
        
        # Normalize
        if audio_tensor.abs().max() > 0:
            audio_tensor = audio_tensor / audio_tensor.abs().max()
        
        return audio_tensor.unsqueeze(0)  # Add batch dimension
    
    def analyze_emotion(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000
    ) -> EmotionResult:
        """
        Analyze emotion in audio.
        
        Args:
            audio: Audio data as numpy array (float32 or int16)
            sample_rate: Sample rate of the audio
            
        Returns:
            EmotionResult with detected emotion and confidence
        """
        # Ensure model is loaded
        if not self._model_loaded:
            if not self.load_model():
                return EmotionResult(
                    emotion="unknown",
                    confidence=0.0,
                    all_emotions={},
                    duration=0.0,
                    success=False,
                    error="Model not loaded"
                )
        
        try:
            import time
            start_time = time.time()
            
            # Calculate duration
            duration = len(audio) / sample_rate
            
            # Check minimum duration
            if duration < 0.5:
                return EmotionResult(
                    emotion="unknown",
                    confidence=0.0,
                    all_emotions={},
                    duration=duration,
                    success=False,
                    error="Audio too short (minimum 0.5 seconds)"
                )
            
            # Preprocess audio
            audio_tensor = self.preprocess_audio(audio, sample_rate)
            
            # Run inference
            with torch.no_grad():
                out_prob, score, index, text_lab = self.model.classify_batch(
                    audio_tensor.to(self.device)
                )
            
            # Extract results
            probs = out_prob.squeeze().cpu().numpy()
            predicted_idx = index.squeeze().item()
            predicted_emotion = text_lab[0]
            confidence = score.squeeze().item()
            
            # Build all emotions dict
            all_emotions = {}
            for i, label in enumerate(self.EMOTION_LABELS):
                if i < len(probs):
                    all_emotions[label] = float(probs[i])
            
            processing_time = time.time() - start_time
            
            return EmotionResult(
                emotion=predicted_emotion,
                confidence=float(confidence),
                all_emotions=all_emotions,
                duration=duration,
                success=True
            )
            
        except Exception as e:
            print(f"❌ Emotion analysis error: {e}")
            return EmotionResult(
                emotion="unknown",
                confidence=0.0,
                all_emotions={},
                duration=0.0,
                success=False,
                error=str(e)
            )
    
    def analyze_emotion_from_bytes(
        self,
        audio_bytes: bytes,
        format: str = "wav"
    ) -> EmotionResult:
        """
        Analyze emotion from audio bytes.
        
        Args:
            audio_bytes: Raw audio file bytes
            format: Audio format (wav, mp3, etc.)
            
        Returns:
            EmotionResult with detected emotion
        """
        try:
            import soundfile as sf
            
            # Load audio from bytes
            audio_buffer = io.BytesIO(audio_bytes)
            audio, sample_rate = sf.read(audio_buffer)
            
            # Convert to float32 if needed
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)
            
            return self.analyze_emotion(audio, sample_rate)
            
        except Exception as e:
            return EmotionResult(
                emotion="unknown",
                confidence=0.0,
                all_emotions={},
                duration=0.0,
                success=False,
                error=f"Failed to load audio: {e}"
            )


# Singleton accessor
_emotion_service: Optional[EmotionRecognitionService] = None


def get_emotion_service() -> EmotionRecognitionService:
    """Get the singleton emotion recognition service."""
    global _emotion_service
    if _emotion_service is None:
        _emotion_service = EmotionRecognitionService()
    return _emotion_service
