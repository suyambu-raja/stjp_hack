"""
Translation API Router
======================
REST API endpoints for NLLB multilingual translation.

Endpoints:
- POST /translate - Translate text between languages
- GET /translate/languages - Get supported languages
- GET /translate/health - Check translation service status
"""

from fastapi import APIRouter, HTTPException, Header, Depends
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, List, Any

from app.services.nllb_translation_service import (
    get_nllb_service,
    NLLBTranslationService,
    SUPPORTED_NLLB_LANGUAGES
)
from app.services.firebase_service import get_firebase_service, FirebaseService


# ============================================================================
# Pydantic Models for Request/Response
# ============================================================================

class TranslationRequest(BaseModel):
    """
    Translation request body schema.
    
    Example:
    {
        "text": "Hello, how are you?",
        "source_lang": "eng_Latn",
        "target_lang": "tam_Taml"
    }
    """
    text: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Text to translate (1-5000 characters)"
    )
    source_lang: str = Field(
        ...,
        pattern=r"^[a-z]{3}_[A-Z][a-z]{3}$",
        description="Source language code (e.g., 'eng_Latn')"
    )
    target_lang: str = Field(
        ...,
        pattern=r"^[a-z]{3}_[A-Z][a-z]{3}$",
        description="Target language code (e.g., 'tam_Taml')"
    )
    
    @validator("text")
    def text_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        return v.strip()
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "Hello, how are you?",
                "source_lang": "eng_Latn",
                "target_lang": "tam_Taml"
            }
        }


class TranslationResponse(BaseModel):
    """Translation response schema."""
    translated_text: str
    source_lang: str
    target_lang: str
    source_language_name: Optional[str] = None
    target_language_name: Optional[str] = None


class BatchTranslationRequest(BaseModel):
    """Batch translation request schema."""
    texts: List[str] = Field(
        ...,
        min_items=1,
        max_items=10,
        description="List of texts to translate (1-10 items)"
    )
    source_lang: str = Field(..., pattern=r"^[a-z]{3}_[A-Z][a-z]{3}$")
    target_lang: str = Field(..., pattern=r"^[a-z]{3}_[A-Z][a-z]{3}$")


class LanguageInfo(BaseModel):
    """Language information schema."""
    code: str
    name: str


class SupportedLanguagesResponse(BaseModel):
    """Supported languages response schema."""
    languages: List[LanguageInfo]
    total_count: int


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str
    model_loaded: bool
    device: str
    supported_languages_count: int


# ============================================================================
# Router Definition
# ============================================================================

router = APIRouter(
    prefix="/translate",
    tags=["Translation"],
    responses={
        401: {"description": "Unauthorized - Invalid or missing Firebase token"},
        400: {"description": "Bad Request - Invalid input"},
        503: {"description": "Service Unavailable - Model not loaded"}
    }
)


# ============================================================================
# Dependency Injection
# ============================================================================

def get_translation_service() -> NLLBTranslationService:
    """Dependency to get the NLLB translation service."""
    return get_nllb_service()


def get_firebase() -> FirebaseService:
    """Dependency to get the Firebase service."""
    return get_firebase_service()


async def verify_firebase_token(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    firebase: FirebaseService = Depends(get_firebase)
) -> Optional[Dict[str, Any]]:
    """
    Verify Firebase ID token from Authorization header.
    
    The header should be in format: "Bearer <id_token>"
    
    Returns:
        Decoded user info if authenticated, None if Firebase not configured.
    
    Raises:
        HTTPException 401 if token is invalid.
    """
    # If Firebase is not initialized, allow unauthenticated access
    # (useful for development/testing)
    if not firebase.is_initialized:
        return None
    
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization header required. Format: 'Bearer <firebase_id_token>'"
        )
    
    # Extract token from Bearer scheme
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header format. Use: 'Bearer <token>'"
        )
    
    id_token = parts[1]
    
    # Verify the token
    result = firebase.verify_id_token(id_token)
    
    if not result["success"]:
        raise HTTPException(
            status_code=401,
            detail=result.get("error", "Authentication failed")
        )
    
    return result


# ============================================================================
# API Endpoints
# ============================================================================

@router.post(
    "",
    response_model=TranslationResponse,
    summary="Translate text",
    description="""
    Translate text from source language to target language using NLLB-200 model.
    
    **Authentication**: Requires Firebase ID token in Authorization header (if Firebase is configured).
    
    **Rate Limiting**: Consider implementing rate limiting for production use.
    """
)
async def translate_text(
    request: TranslationRequest,
    service: NLLBTranslationService = Depends(get_translation_service),
    firebase: FirebaseService = Depends(get_firebase),
    user: Optional[Dict] = Depends(verify_firebase_token)
):
    """
    Translate text between languages.
    
    - **text**: The text to translate (required, 1-5000 chars)
    - **source_lang**: Source language code like 'eng_Latn' (required)
    - **target_lang**: Target language code like 'tam_Taml' (required)
    """
    # Perform translation
    result = service.translate(
        text=request.text,
        source_lang=request.source_lang,
        target_lang=request.target_lang
    )
    
    # Log translation to Firestore (if Firebase is configured and user is authenticated)
    if firebase.is_initialized and user:
        firebase.log_translation(
            user_id=user.get("user_id", "anonymous"),
            source_lang=request.source_lang,
            target_lang=request.target_lang,
            input_text=request.text,
            translated_text=result.get("translated_text", ""),
            success=result["success"],
            error_message=result.get("error")
        )
    
    # Handle translation failure
    if not result["success"]:
        raise HTTPException(
            status_code=400 if "Unsupported" in result.get("error", "") else 503,
            detail=result.get("error", "Translation failed")
        )
    
    return TranslationResponse(
        translated_text=result["translated_text"],
        source_lang=result["source_lang"],
        target_lang=result["target_lang"],
        source_language_name=result.get("source_language_name"),
        target_language_name=result.get("target_language_name")
    )


@router.post(
    "/batch",
    summary="Batch translate texts",
    description="Translate multiple texts at once (max 10 texts per request)"
)
async def batch_translate(
    request: BatchTranslationRequest,
    service: NLLBTranslationService = Depends(get_translation_service),
    user: Optional[Dict] = Depends(verify_firebase_token)
):
    """Batch translate multiple texts."""
    results = service.batch_translate(
        texts=request.texts,
        source_lang=request.source_lang,
        target_lang=request.target_lang
    )
    
    return {
        "results": [
            {
                "translated_text": r.get("translated_text"),
                "success": r.get("success"),
                "error": r.get("error")
            }
            for r in results
        ],
        "total": len(results),
        "successful": sum(1 for r in results if r.get("success"))
    }


@router.get(
    "/languages",
    response_model=SupportedLanguagesResponse,
    summary="Get supported languages",
    description="Get list of all supported language codes and names"
)
async def get_supported_languages():
    """
    Get all supported languages for translation.
    
    Returns language codes (like 'eng_Latn') and human-readable names.
    """
    languages = [
        LanguageInfo(code=code, name=name)
        for code, name in SUPPORTED_NLLB_LANGUAGES.items()
    ]
    
    return SupportedLanguagesResponse(
        languages=sorted(languages, key=lambda x: x.name),
        total_count=len(languages)
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check translation service health",
    description="Check if the translation model is loaded and ready"
)
async def check_health(
    service: NLLBTranslationService = Depends(get_translation_service)
):
    """Check translation service health status."""
    return HealthResponse(
        status="healthy" if service._model_loaded else "model_not_loaded",
        model_loaded=service._model_loaded,
        device=service.device,
        supported_languages_count=len(SUPPORTED_NLLB_LANGUAGES)
    )


@router.get(
    "/history",
    summary="Get translation history",
    description="Get authenticated user's translation history from Firestore"
)
async def get_translation_history(
    limit: int = 50,
    firebase: FirebaseService = Depends(get_firebase),
    user: Optional[Dict] = Depends(verify_firebase_token)
):
    """Get translation history for the authenticated user."""
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required to view translation history"
        )
    
    result = firebase.get_user_translation_history(
        user_id=user.get("user_id"),
        limit=min(limit, 100)  # Cap at 100 records
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=503,
            detail=result.get("error", "Failed to fetch history")
        )
    
    return result


# ============================================================================
# Export router
# ============================================================================
translation_router = router
