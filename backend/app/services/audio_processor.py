"""
Audio Processing Service
========================
This module handles audio preprocessing for the real-time translation pipeline.

Features:
- Voice Activity Detection (VAD) using Silero VAD
- Noise suppression using spectral gating (noisereduce)
- Audio normalization and resampling
- Chunk-based processing for streaming
"""

import io
import wave
import numpy as np
from typing import Optional, Dict, List, Tuple, Generator
from dataclasses import dataclass
import threading

# Audio processing
try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    print("⚠️ librosa not available. Some audio features disabled.")

try:
    import noisereduce as nr
    NOISEREDUCE_AVAILABLE = True
except ImportError:
    NOISEREDUCE_AVAILABLE = False
    print("⚠️ noisereduce not available. Noise suppression disabled.")

# VAD
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("⚠️ torch not available. VAD disabled.")


@dataclass
class AudioChunk:
    """Represents a chunk of audio data."""
    data: np.ndarray
    sample_rate: int
    is_speech: bool = True
    confidence: float = 1.0
    timestamp_start: float = 0.0
    timestamp_end: float = 0.0


class SileroVAD:
    """
    Voice Activity Detection using Silero VAD model.
    
    Detects speech segments in audio streams for efficient processing.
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
        self.utils = None
        self._model_loaded = False
        self._initialized = True
        self.sample_rate = 16000  # Silero VAD requires 16kHz
        
        print("🎤 Silero VAD initialized")
    
    def load_model(self) -> bool:
        """Load the Silero VAD model."""
        if self._model_loaded:
            return True
            
        if not TORCH_AVAILABLE:
            print("❌ Cannot load VAD: torch not available")
            return False
            
        try:
            print("📥 Loading Silero VAD model...")
            model, utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad',
                model='silero_vad',
                force_reload=False,
                trust_repo=True
            )
            self.model = model
            self.utils = utils
            self._model_loaded = True
            print("✅ Silero VAD model loaded")
            return True
        except Exception as e:
            print(f"❌ Failed to load Silero VAD: {e}")
            return False
    
    def detect_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        threshold: float = 0.5
    ) -> Tuple[bool, float]:
        """
        Detect if audio contains speech.
        
        Args:
            audio: Audio data as numpy array (float32, mono)
            sample_rate: Sample rate of the audio
            threshold: Confidence threshold for speech detection
            
        Returns:
            Tuple of (is_speech, confidence)
        """
        if not self._model_loaded:
            if not self.load_model():
                return True, 1.0  # Fallback: assume speech
        
        try:
            # Resample if needed
            if sample_rate != self.sample_rate:
                if LIBROSA_AVAILABLE:
                    audio = librosa.resample(
                        audio.astype(np.float32),
                        orig_sr=sample_rate,
                        target_sr=self.sample_rate
                    )
                else:
                    # Simple decimation fallback
                    ratio = sample_rate // self.sample_rate
                    audio = audio[::ratio] if ratio > 1 else audio
            
            # Ensure float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)
            
            # Normalize
            if np.max(np.abs(audio)) > 0:
                audio = audio / np.max(np.abs(audio))
            
            # Convert to tensor
            audio_tensor = torch.from_numpy(audio)
            
            # Get speech probability
            with torch.no_grad():
                speech_prob = self.model(audio_tensor, self.sample_rate).item()
            
            is_speech = speech_prob >= threshold
            return is_speech, speech_prob
            
        except Exception as e:
            print(f"⚠️ VAD error: {e}")
            return True, 1.0  # Fallback: assume speech
    
    def get_speech_timestamps(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        threshold: float = 0.5,
        min_speech_duration_ms: int = 250,
        min_silence_duration_ms: int = 100
    ) -> List[Dict[str, float]]:
        """
        Get timestamps of speech segments in audio.
        
        Returns:
            List of dicts with 'start' and 'end' times in seconds
        """
        if not self._model_loaded:
            if not self.load_model():
                return [{"start": 0, "end": len(audio) / sample_rate}]
        
        try:
            # Resample if needed
            if sample_rate != self.sample_rate:
                if LIBROSA_AVAILABLE:
                    audio = librosa.resample(
                        audio.astype(np.float32),
                        orig_sr=sample_rate,
                        target_sr=self.sample_rate
                    )
                    sample_rate = self.sample_rate
            
            # Get timestamps using Silero utils
            get_speech_timestamps = self.utils[0]
            
            audio_tensor = torch.from_numpy(audio.astype(np.float32))
            
            speech_timestamps = get_speech_timestamps(
                audio_tensor,
                self.model,
                sampling_rate=sample_rate,
                threshold=threshold,
                min_speech_duration_ms=min_speech_duration_ms,
                min_silence_duration_ms=min_silence_duration_ms
            )
            
            # Convert to seconds
            return [
                {
                    "start": ts["start"] / sample_rate,
                    "end": ts["end"] / sample_rate
                }
                for ts in speech_timestamps
            ]
            
        except Exception as e:
            print(f"⚠️ Speech timestamp error: {e}")
            return [{"start": 0, "end": len(audio) / sample_rate}]


class AudioProcessor:
    """
    Main audio processing service for the translation pipeline.
    
    Handles:
    - Audio normalization and resampling
    - Noise reduction (spectral gating)
    - VAD integration
    - Streaming chunk processing
    """
    
    def __init__(self, target_sample_rate: int = 16000):
        self.target_sample_rate = target_sample_rate
        self.vad = SileroVAD()
        
        # Processing state for streaming
        self._audio_buffer = np.array([], dtype=np.float32)
        self._chunk_duration_ms = 2000  # Process in 2000ms chunks for better ASR context
        self._min_chunk_samples = int(target_sample_rate * self._chunk_duration_ms / 1000)
        
        print(f"🔊 AudioProcessor initialized (target SR: {target_sample_rate}Hz)")
    
    def normalize_audio(self, audio: np.ndarray) -> np.ndarray:
        """Normalize audio to [-1, 1] range."""
        if audio.dtype == np.int16:
            audio = audio.astype(np.float32) / 32768.0
        elif audio.dtype == np.int32:
            audio = audio.astype(np.float32) / 2147483648.0
        elif audio.dtype == np.float64:
            audio = audio.astype(np.float32)
        
        # Peak normalization
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val * 0.95
        
        return audio
    
    def resample(
        self,
        audio: np.ndarray,
        orig_sr: int,
        target_sr: Optional[int] = None
    ) -> np.ndarray:
        """Resample audio to target sample rate."""
        target_sr = target_sr or self.target_sample_rate
        
        if orig_sr == target_sr:
            return audio
        
        if LIBROSA_AVAILABLE:
            return librosa.resample(
                audio.astype(np.float32),
                orig_sr=orig_sr,
                target_sr=target_sr
            )
        else:
            # Simple linear interpolation fallback
            duration = len(audio) / orig_sr
            new_length = int(duration * target_sr)
            indices = np.linspace(0, len(audio) - 1, new_length)
            return np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)
    
    def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int,
        stationary: bool = True
    ) -> np.ndarray:
        """
        Apply noise reduction using spectral gating.
        
        Args:
            audio: Input audio
            sample_rate: Sample rate
            stationary: If True, assume stationary noise (faster)
        """
        if not NOISEREDUCE_AVAILABLE:
            return audio
        
        try:
            reduced = nr.reduce_noise(
                y=audio,
                sr=sample_rate,
                stationary=stationary,
                prop_decrease=0.75
            )
            return reduced.astype(np.float32)
        except Exception as e:
            print(f"⚠️ Noise reduction failed: {e}")
            return audio
    
    def process_audio(
        self,
        audio: np.ndarray,
        sample_rate: int,
        apply_vad: bool = True,
        apply_noise_reduction: bool = True,
        vad_threshold: float = 0.3
    ) -> AudioChunk:
        """
        Full audio processing pipeline.
        
        Args:
            audio: Raw audio data
            sample_rate: Original sample rate
            apply_vad: Whether to run VAD
            apply_noise_reduction: Whether to apply noise reduction
            vad_threshold: VAD confidence threshold
            
        Returns:
            Processed AudioChunk
        """
        # Normalize
        audio = self.normalize_audio(audio)
        
        # Resample to target rate
        if sample_rate != self.target_sample_rate:
            audio = self.resample(audio, sample_rate)
            sample_rate = self.target_sample_rate
        
        # Noise reduction
        if apply_noise_reduction:
            audio = self.reduce_noise(audio, sample_rate)
        
        # VAD
        is_speech = True
        confidence = 1.0
        if apply_vad:
            is_speech, confidence = self.vad.detect_speech(
                audio, sample_rate, vad_threshold
            )
        
        return AudioChunk(
            data=audio,
            sample_rate=sample_rate,
            is_speech=is_speech,
            confidence=confidence,
            timestamp_start=0.0,
            timestamp_end=len(audio) / sample_rate
        )
    
    def process_stream(
        self,
        audio_chunk: np.ndarray,
        sample_rate: int,
        flush: bool = False
    ) -> Generator[AudioChunk, None, None]:
        """
        Process streaming audio in chunks.
        
        Buffers incoming audio and yields processed chunks when enough
        data is available.
        
        Args:
            audio_chunk: Incoming audio data
            sample_rate: Sample rate of incoming audio
            flush: If True, process remaining buffer even if short
            
        Yields:
            Processed AudioChunk objects
        """
        # Normalize and resample incoming chunk
        audio_chunk = self.normalize_audio(audio_chunk)
        if sample_rate != self.target_sample_rate:
            audio_chunk = self.resample(audio_chunk, sample_rate)
        
        # Add to buffer
        self._audio_buffer = np.concatenate([self._audio_buffer, audio_chunk])
        
        # Process complete chunks
        while len(self._audio_buffer) >= self._min_chunk_samples or (flush and len(self._audio_buffer) > 0):
            if len(self._audio_buffer) >= self._min_chunk_samples:
                chunk_data = self._audio_buffer[:self._min_chunk_samples]
                self._audio_buffer = self._audio_buffer[self._min_chunk_samples:]
            else:
                chunk_data = self._audio_buffer
                self._audio_buffer = np.array([], dtype=np.float32)
            
            # Process chunk
            processed = self.process_audio(
                chunk_data,
                self.target_sample_rate,
                apply_vad=True,
                apply_noise_reduction=True
            )
            
            yield processed
            
            if len(self._audio_buffer) < self._min_chunk_samples and not flush:
                break
    
    def reset_stream(self):
        """Reset the streaming buffer."""
        self._audio_buffer = np.array([], dtype=np.float32)
    
    def audio_to_bytes(
        self,
        audio: np.ndarray,
        sample_rate: int,
        format: str = "wav"
    ) -> bytes:
        """Convert numpy audio to bytes (WAV format)."""
        # Ensure int16 for WAV
        if audio.dtype == np.float32 or audio.dtype == np.float64:
            audio = (audio * 32767).astype(np.int16)
        
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(audio.tobytes())
        
        return buffer.getvalue()
    
    def bytes_to_audio(self, audio_bytes: bytes) -> Tuple[np.ndarray, int]:
        """Convert WAV bytes to numpy array."""
        buffer = io.BytesIO(audio_bytes)
        with wave.open(buffer, 'rb') as wf:
            sample_rate = wf.getframerate()
            n_channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            n_frames = wf.getnframes()
            
            raw_data = wf.readframes(n_frames)
            
            if sample_width == 2:
                audio = np.frombuffer(raw_data, dtype=np.int16)
            elif sample_width == 4:
                audio = np.frombuffer(raw_data, dtype=np.int32)
            else:
                audio = np.frombuffer(raw_data, dtype=np.uint8)
            
            # Convert to mono if stereo
            if n_channels == 2:
                audio = audio.reshape(-1, 2).mean(axis=1)
            
            return audio.astype(np.float32), sample_rate


# Singleton accessor
_audio_processor: Optional[AudioProcessor] = None


def get_audio_processor() -> AudioProcessor:
    """Get the singleton AudioProcessor instance."""
    global _audio_processor
    if _audio_processor is None:
        _audio_processor = AudioProcessor()
    return _audio_processor
