from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    """Types of chat messages."""
    USER = "user"
    BOT = "bot"
    SYSTEM = "system"
    STATUS = "status"


class ChatMessage(BaseModel):
    """Schema for chat messages."""
    id: Optional[int] = None
    type: MessageType
    content: str
    lang: str = "en"
    timestamp: datetime = Field(default_factory=datetime.now)


class ChatRequest(BaseModel):
    """Schema for incoming chat requests."""
    type: str = "message"
    content: str
    lang: str = "en"


class ChatResponse(BaseModel):
    """Schema for chat responses."""
    type: MessageType = MessageType.BOT
    content: str
    lang: str = "en"
    timestamp: datetime = Field(default_factory=datetime.now)


class TranscriptionRequest(BaseModel):
    """Schema for transcription requests."""
    audio_url: Optional[str] = None
    video_url: Optional[str] = None
    language: str = "en"


class TranscriptionResponse(BaseModel):
    """Schema for transcription responses."""
    text: str
    language: str
    duration: Optional[float] = None
    segments: Optional[List[dict]] = None


class TranslationRequest(BaseModel):
    """Schema for translation requests."""
    text: str
    source_lang: str = "auto"
    target_lang: str = "en"


class TranslationResponse(BaseModel):
    """Schema for translation responses."""
    original_text: str
    translated_text: str
    source_lang: str
    target_lang: str


class HealthResponse(BaseModel):
    """Schema for health check response."""
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.now)
