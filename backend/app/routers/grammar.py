from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Optional
from app.services.grammar_service import get_grammar_service
from app.services.firebase_admin_service import verify_token

router = APIRouter(prefix="/api/grammar", tags=["grammar"])

class GrammarRequest(BaseModel):
    text: str

class GrammarResponse(BaseModel):
    original_text: str
    corrected_text: str
    was_corrected: bool

def get_current_user(authorization: str = Header(None)):
    """Validates Firebase ID Token from Authorization Header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    
    token = authorization.split("Bearer ")[1]
    user = verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

@router.post("/correct-text", response_model=GrammarResponse)
async def correct_text(
    request: GrammarRequest,
    user: dict = Depends(get_current_user)
):
    """
    Corrects grammar and spelling for the input text.
    Authenticated endpoint.
    """
    # Validation
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    if len(text) > 1000:
        raise HTTPException(status_code=400, detail="Text length exceeds 1000 characters")

    service = get_grammar_service()
    
    # Ensure model is ready (lazy load trigger)
    if not service._model_loaded:
        success = service.load_model()
        if not success:
            raise HTTPException(status_code=503, detail="Grammar service unavailable")

    result = service.correct_text(text, num_beams=4)
    
    # Optional: Log to Firestore here using user['uid']
    
    return GrammarResponse(
        original_text=result.original_text,
        corrected_text=result.corrected_text,
        was_corrected=result.was_corrected
    )
