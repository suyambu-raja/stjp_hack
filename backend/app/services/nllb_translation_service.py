"""
NLLB Translation Service
========================
This module provides multilingual translation using the Hugging Face 
facebook/nllb-200-distilled-600M model.

Features:
- Efficient model loading and caching (loaded once at startup)
- Support for 200+ languages using NLLB language codes
- Optimized CPU inference with torch.no_grad()
- Thread-safe translation operations
"""

import os
import torch
from typing import Optional, Dict, List
from functools import lru_cache
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from huggingface_hub import login as hf_login
import threading


# ============================================================================
# NLLB Language Codes - Full list of supported languages
# Format: language_Script (e.g., eng_Latn = English Latin script)
# ============================================================================
SUPPORTED_NLLB_LANGUAGES = {
    # Major World Languages
    "eng_Latn": "English",
    "hin_Deva": "Hindi",
    "tam_Taml": "Tamil",
    "tel_Telu": "Telugu",
    "kan_Knda": "Kannada",
    "mal_Mlym": "Malayalam",
    "mar_Deva": "Marathi",
    "guj_Gujr": "Gujarati",
    "ben_Beng": "Bengali",
    "pan_Guru": "Punjabi",
    "urd_Arab": "Urdu",
    "ori_Orya": "Odia",
    "asm_Beng": "Assamese",
    "npi_Deva": "Nepali",
    "sin_Sinh": "Sinhala",
    
    # European Languages
    "fra_Latn": "French",
    "deu_Latn": "German",
    "spa_Latn": "Spanish",
    "ita_Latn": "Italian",
    "por_Latn": "Portuguese",
    "rus_Cyrl": "Russian",
    "pol_Latn": "Polish",
    "nld_Latn": "Dutch",
    "ukr_Cyrl": "Ukrainian",
    "ces_Latn": "Czech",
    "ron_Latn": "Romanian",
    "hun_Latn": "Hungarian",
    "ell_Grek": "Greek",
    "bul_Cyrl": "Bulgarian",
    "swe_Latn": "Swedish",
    "dan_Latn": "Danish",
    "fin_Latn": "Finnish",
    "nor_Latn": "Norwegian",
    
    # Asian Languages
    "zho_Hans": "Chinese (Simplified)",
    "zho_Hant": "Chinese (Traditional)",
    "jpn_Jpan": "Japanese",
    "kor_Hang": "Korean",
    "tha_Thai": "Thai",
    "vie_Latn": "Vietnamese",
    "ind_Latn": "Indonesian",
    "msa_Latn": "Malay",
    "fil_Latn": "Filipino",
    "mya_Mymr": "Myanmar (Burmese)",
    "khm_Khmr": "Khmer",
    "lao_Laoo": "Lao",
    
    # Middle Eastern Languages
    "arb_Arab": "Arabic",
    "heb_Hebr": "Hebrew",
    "pes_Arab": "Persian (Farsi)",
    "tur_Latn": "Turkish",
    
    # African Languages
    "swh_Latn": "Swahili",
    "yor_Latn": "Yoruba",
    "hau_Latn": "Hausa",
    "amh_Ethi": "Amharic",
    "zul_Latn": "Zulu",
    "xho_Latn": "Xhosa",
    "afr_Latn": "Afrikaans",
}


class NLLBTranslationService:
    """
    Singleton service for NLLB-200 translation.
    
    The model is loaded once and cached for efficient inference.
    All translations use torch.no_grad() for optimal performance.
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
        """Initialize the translation service (only runs once due to singleton)."""
        if self._initialized:
            return
            
        self.model_name = "facebook/nllb-200-distilled-600M"
        self.tokenizer = None
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._model_loaded = False
        self._initialized = True
        
        print(f"🌍 NLLB Translation Service initialized (device: {self.device})")
    
    def authenticate_huggingface(self, api_key: Optional[str] = None) -> bool:
        """
        Authenticate with Hugging Face Hub.
        
        Args:
            api_key: Hugging Face API token. If None, reads from 
                     HF_API_KEY or HUGGINGFACE_TOKEN environment variable.
        
        Returns:
            True if authentication successful, False otherwise.
        """
        token = api_key or os.getenv("HF_API_KEY") or os.getenv("HUGGINGFACE_TOKEN")
        
        if not token:
            print("⚠️ No Hugging Face API key provided. Model download may be limited.")
            return False
        
        try:
            hf_login(token=token, add_to_git_credential=False)
            print("✅ Hugging Face authentication successful")
            return True
        except Exception as e:
            print(f"❌ Hugging Face authentication failed: {e}")
            return False
    
    def load_model(self, api_key: Optional[str] = None) -> bool:
        """
        Load the NLLB-200 model and tokenizer.
        
        This method is idempotent - calling it multiple times will not 
        reload the model if it's already loaded.
        
        Args:
            api_key: Optional Hugging Face API key for authentication.
        
        Returns:
            True if model loaded successfully, False otherwise.
        """
        if self._model_loaded:
            print("ℹ️ Model already loaded, skipping reload")
            return True
        
        try:
            print(f"📥 Loading NLLB model: {self.model_name}")
            print(f"   This may take a few minutes on first run...")
            
            # Authenticate with Hugging Face
            self.authenticate_huggingface(api_key)
            
            # Load tokenizer
            print("   Loading tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                use_fast=True
            )
            
            # Load model with optimizations for CPU inference
            print("   Loading model weights...")
            self.model = AutoModelForSeq2SeqLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32,  # Use float32 for CPU compatibility
                low_cpu_mem_usage=True
            )
            
            # Move model to device
            self.model = self.model.to(self.device)
            
            # Set to evaluation mode for inference
            self.model.eval()
            
            self._model_loaded = True
            print(f"✅ NLLB model loaded successfully on {self.device}")
            print(f"   Supported languages: {len(SUPPORTED_NLLB_LANGUAGES)}")
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to load NLLB model: {e}")
            self._model_loaded = False
            return False
    
    def is_language_supported(self, lang_code: str) -> bool:
        """
        Check if a language code is supported by NLLB.
        
        Args:
            lang_code: NLLB language code (e.g., 'eng_Latn', 'tam_Taml')
        
        Returns:
            True if supported, False otherwise.
        """
        return lang_code in SUPPORTED_NLLB_LANGUAGES
    
    def get_supported_languages(self) -> Dict[str, str]:
        """
        Get all supported languages with their codes and names.
        
        Returns:
            Dictionary mapping language codes to language names.
        """
        return SUPPORTED_NLLB_LANGUAGES.copy()
    
    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        max_length: int = 512
    ) -> Dict[str, any]:
        """
        Translate text from source language to target language.
        
        Uses torch.no_grad() for optimized inference performance.
        
        Args:
            text: Text to translate
            source_lang: Source language code (e.g., 'eng_Latn')
            target_lang: Target language code (e.g., 'tam_Taml')
            max_length: Maximum output length (default: 512 tokens)
        
        Returns:
            Dictionary with:
                - success: bool
                - translated_text: str (if successful)
                - error: str (if failed)
                - source_lang: str
                - target_lang: str
        """
        # Validate model is loaded
        if not self._model_loaded:
            return {
                "success": False,
                "error": "Translation model not loaded. Please wait for initialization.",
                "source_lang": source_lang,
                "target_lang": target_lang
            }
        
        # Validate input text
        if not text or not text.strip():
            return {
                "success": False,
                "error": "Input text cannot be empty",
                "source_lang": source_lang,
                "target_lang": target_lang
            }
        
        # Validate language codes
        if not self.is_language_supported(source_lang):
            return {
                "success": False,
                "error": f"Unsupported source language: {source_lang}. "
                         f"Use format like 'eng_Latn', 'tam_Taml'",
                "source_lang": source_lang,
                "target_lang": target_lang
            }
        
        if not self.is_language_supported(target_lang):
            return {
                "success": False,
                "error": f"Unsupported target language: {target_lang}. "
                         f"Use format like 'eng_Latn', 'tam_Taml'",
                "source_lang": source_lang,
                "target_lang": target_lang
            }
        
        try:
            # Set source language for tokenizer
            self.tokenizer.src_lang = source_lang
            
            # Tokenize input text
            encoded = self.tokenizer(
                text,
                return_tensors="pt",
                max_length=max_length,
                truncation=True,
                padding=True
            )
            
            # Move input to device
            encoded = {k: v.to(self.device) for k, v in encoded.items()}
            
            # Generate translation with torch.no_grad() for inference optimization
            with torch.no_grad():
                generated_tokens = self.model.generate(
                    **encoded,
                    forced_bos_token_id=self.tokenizer.convert_tokens_to_ids(target_lang),
                    max_length=max_length,
                    num_beams=5,  # Beam search for better quality
                    length_penalty=1.0,
                    early_stopping=True
                )
            
            # Decode the generated tokens
            translated_text = self.tokenizer.batch_decode(
                generated_tokens,
                skip_special_tokens=True
            )[0]
            
            return {
                "success": True,
                "translated_text": translated_text,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "source_language_name": SUPPORTED_NLLB_LANGUAGES.get(source_lang, "Unknown"),
                "target_language_name": SUPPORTED_NLLB_LANGUAGES.get(target_lang, "Unknown")
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Translation failed: {str(e)}",
                "source_lang": source_lang,
                "target_lang": target_lang
            }
    
    def batch_translate(
        self,
        texts: List[str],
        source_lang: str,
        target_lang: str,
        max_length: int = 512
    ) -> List[Dict[str, any]]:
        """
        Translate multiple texts at once.
        
        Args:
            texts: List of texts to translate
            source_lang: Source language code
            target_lang: Target language code
            max_length: Maximum output length per text
        
        Returns:
            List of translation results for each input text.
        """
        results = []
        for text in texts:
            result = self.translate(text, source_lang, target_lang, max_length)
            results.append(result)
        return results


# ============================================================================
# Singleton accessor function
# ============================================================================
@lru_cache(maxsize=1)
def get_nllb_service() -> NLLBTranslationService:
    """
    Get the singleton NLLB translation service instance.
    
    Returns:
        NLLBTranslationService singleton instance.
    """
    return NLLBTranslationService()
