"""
Grammar Correction Service
==========================
Text grammar and spelling correction using T5-base model.

Model: vennify/t5-base-grammar-correction
- Open source, runs locally
- No API keys required
- CPU-optimized inference
"""

import threading
import os
from typing import Optional, Dict
from dataclasses import dataclass

# Transformers
try:
    import torch
    from transformers import T5ForConditionalGeneration, T5Tokenizer
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    print("⚠️ transformers not available. Grammar correction disabled.")


@dataclass
class CorrectionResult:
    """Result of grammar correction."""
    original_text: str
    corrected_text: str
    was_corrected: bool


class GrammarCorrectionService:
    """
    Grammar and spelling correction service using T5.
    
    Uses the vennify/t5-base-grammar-correction model for high-quality
    grammar correction without external APIs.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    # Configuration
    MODEL_NAME = "vennify/t5-base-grammar-correction"
    HF_TOKEN = os.getenv("HF_TOKEN")
    MAX_INPUT_LENGTH = 512
    MAX_OUTPUT_LENGTH = 512
    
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
        self.tokenizer = None
        self._model_loaded = False
        self._initialized = True
        self.device = "cpu"  # CPU for compatibility
        
        print("📝 Grammar Correction Service initialized")
    
    def load_model(self) -> bool:
        """
        Load the T5 grammar correction model.
        
        The model is loaded once and cached for all requests.
        """
        if self._model_loaded:
            return True
        
        if not TRANSFORMERS_AVAILABLE:
            print("❌ Cannot load grammar model: transformers not available")
            return False
        
        try:
            print(f"📥 Loading grammar correction model: {self.MODEL_NAME}")
            print("   This may take a few minutes on first run...")
            
            # Load tokenizer
            tokenizer_kwargs = {
                "legacy": False,
            }
            if self.HF_TOKEN:
                tokenizer_kwargs["token"] = self.HF_TOKEN

            self.tokenizer = T5Tokenizer.from_pretrained(self.MODEL_NAME, **tokenizer_kwargs)
            
            # Load model with CPU optimizations
            model_kwargs = {
                "torch_dtype": torch.float32,
                "low_cpu_mem_usage": True,
            }
            if self.HF_TOKEN:
                model_kwargs["token"] = self.HF_TOKEN

            self.model = T5ForConditionalGeneration.from_pretrained(self.MODEL_NAME, **model_kwargs)
            
            # Move to device and set eval mode
            self.model = self.model.to(self.device)
            self.model.eval()
            
            self._model_loaded = True
            print("✅ Grammar correction model loaded")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load grammar model: {e}")
            self._model_loaded = False
            return False
    
    def correct_text(
        self,
        text: str,
        num_beams: int = 4,
        max_length: Optional[int] = None
    ) -> CorrectionResult:
        """
        Correct grammar and spelling in text.
        
        Args:
            text: Input text to correct
            num_beams: Beam search width (higher = better quality, slower)
            max_length: Maximum output length
            
        Returns:
            CorrectionResult with original and corrected text
        """
        # Validate input
        if not text or not text.strip():
            return CorrectionResult(
                original_text=text,
                corrected_text=text,
                was_corrected=False
            )
        
        # Trim whitespace
        text = text.strip()
        
        # Check length limit
        if len(text) > 5000:
            return CorrectionResult(
                original_text=text,
                corrected_text=text,
                was_corrected=False
            )
        
        # Ensure model is loaded
        if not self._model_loaded:
            if not self.load_model():
                return CorrectionResult(
                    original_text=text,
                    corrected_text=text,
                    was_corrected=False
                )
        
        try:
            max_length = max_length or self.MAX_OUTPUT_LENGTH
            
            # Tokenize input
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                max_length=self.MAX_INPUT_LENGTH,
                truncation=True,
                padding=True
            )
            
            # Move to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Generate correction with beam search
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_length=max_length,
                    num_beams=num_beams,
                    early_stopping=True,
                    length_penalty=1.0
                )
            
            # Decode output
            corrected_text = self.tokenizer.decode(
                outputs[0],
                skip_special_tokens=True
            )
            
            # Check if actually corrected
            was_corrected = corrected_text.strip() != text.strip()
            
            return CorrectionResult(
                original_text=text,
                corrected_text=corrected_text,
                was_corrected=was_corrected
            )
            
        except Exception as e:
            print(f"❌ Grammar correction error: {e}")
            return CorrectionResult(
                original_text=text,
                corrected_text=text,
                was_corrected=False
            )
    
    def correct_batch(
        self,
        texts: list,
        num_beams: int = 4
    ) -> list:
        """
        Correct grammar in multiple texts.
        
        Args:
            texts: List of texts to correct
            num_beams: Beam search width
            
        Returns:
            List of CorrectionResult objects
        """
        return [self.correct_text(t, num_beams) for t in texts]


# Singleton accessor
_grammar_service: Optional[GrammarCorrectionService] = None


def get_grammar_service() -> GrammarCorrectionService:
    """Get the singleton grammar correction service."""
    global _grammar_service
    if _grammar_service is None:
        _grammar_service = GrammarCorrectionService()
    return _grammar_service
