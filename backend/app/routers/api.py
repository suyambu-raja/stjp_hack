from fastapi import APIRouter, HTTPException
from app.models import (
    ChatRequest,
    ChatResponse,
    TranslationRequest,
    TranslationResponse,
    HealthResponse
)
from app.services import gemini_service

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0"
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """REST endpoint for chat (alternative to WebSocket)."""
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be empty")
    
    response_text = await gemini_service.chat_response(request.content, request.lang)
    
    return ChatResponse(
        content=response_text,
        lang=request.lang
    )


@router.post("/summarize")
async def summarize(transcript: str):
    """Summarize a conversation transcript."""
    if not transcript.strip():
        raise HTTPException(status_code=400, detail="Transcript cannot be empty")
    
    summary = await gemini_service.summarize_conversation(transcript)
    
    if not summary:
        raise HTTPException(status_code=500, detail="Could not generate summary")
    
    return {"summary": summary}


@router.post("/polish")
async def polish_text(text: str):
    """Polish and improve text."""
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    polished = await gemini_service.polish_text(text)
    
    return {"original": text, "polished": polished or text}


@router.post("/translate", response_model=TranslationResponse)
async def translate(request: TranslationRequest):
    """Translate text to target language."""
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    translated = await gemini_service.translate_text(request.text, request.target_lang)
    
    if not translated:
        raise HTTPException(status_code=500, detail="Translation failed")
    
    return TranslationResponse(
        original_text=request.text,
        translated_text=translated,
        source_lang=request.source_lang,
        target_lang=request.target_lang
    )


@router.get("/status")
async def api_status():
    """Get API status and available services."""
    return {
        "status": "online",
        "services": {
            "gemini": gemini_service.is_available,
            "chat": True,
            "translation": gemini_service.is_available,
            "transcription": False  # Will be enabled when implemented
        }
    }
