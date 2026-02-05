"""
Translation API Router - In-Memory Version
==========================================
REST API endpoints for translation with in-memory logging (No SQL, No Firebase).
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List

from app.services.nllb_translation_service import (
    get_nllb_service,
    NLLBTranslationService,
    SUPPORTED_NLLB_LANGUAGES
)
from app.services.memory_db import get_memory_db, MemoryDB
from app.routers.auth import get_optional_user, get_current_user
from app.models.user_schemas import UserResponse

router = APIRouter(prefix="/translate", tags=["Translation"])

class TranslationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    source_lang: str = Field(..., pattern=r"^[a-z]{3}_[A-Z][a-z]{3}$")
    target_lang: str = Field(..., pattern=r"^[a-z]{3}_[A-Z][a-z]{3}$")

class TranslationResponse(BaseModel):
    translated_text: str
    source_lang: str
    target_lang: str

@router.post("", response_model=TranslationResponse)
async def translate_text(
    request: TranslationRequest,
    service: NLLBTranslationService = Depends(get_nllb_service),
    db: MemoryDB = Depends(get_memory_db),
    user: Optional[UserResponse] = Depends(get_optional_user)
):
    """Translate text with in-memory logging."""
    result = service.translate(
        text=request.text,
        source_lang=request.source_lang,
        target_lang=request.target_lang
    )
    
    # Log to MemoryDB instead of Firebase/Firestore
    db.log_translation(
        user_id=user.id if user else None,
        source_lang=request.source_lang,
        target_lang=request.target_lang,
        source_text=request.text,
        translated_text=result.get("translated_text"),
        success=result["success"],
        error_message=result.get("error")
    )
    
    if not result["success"]:
        raise HTTPException(status_code=503, detail=result.get("error", "Translation failed"))
    
    return TranslationResponse(
        translated_text=result["translated_text"],
        source_lang=result["source_lang"],
        target_lang=result["target_lang"]
    )

@router.get("/languages")
async def get_supported_languages():
    """Get all supported languages."""
    return {
        "languages": [{"code": k, "name": v} for k, v in SUPPORTED_NLLB_LANGUAGES.items()],
        "total_count": len(SUPPORTED_NLLB_LANGUAGES)
    }

@router.get("/history")
async def get_translation_history(
    limit: int = 50,
    db: MemoryDB = Depends(get_memory_db),
    user: UserResponse = Depends(get_current_user)
):
    """Get user's translation history from memory."""
    return {
        "history": db.get_user_history(user.id, limit),
        "user_id": user.id
    }

translation_router = router

