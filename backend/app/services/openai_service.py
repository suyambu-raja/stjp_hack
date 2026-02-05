from openai import OpenAI
from typing import Optional
from app.core import get_settings


class OpenAIService:
    """Service for interacting with OpenAI API."""
    
    def __init__(self):
        self.settings = get_settings()
        self._client = None
    
    def _get_client(self) -> Optional[OpenAI]:
        """Get or create OpenAI client."""
        if self._client is None and self.settings.openai_api_key:
            self._client = OpenAI(api_key=self.settings.openai_api_key)
        return self._client
    
    @property
    def is_available(self) -> bool:
        """Check if OpenAI API is available."""
        return bool(self.settings.openai_api_key)
    
    async def generate_response(
        self, 
        prompt: str, 
        system_message: Optional[str] = None,
        model: str = "gpt-4o-mini"
    ) -> Optional[str]:
        """Generate a response using OpenAI API."""
        client = self._get_client()
        if not client:
            return None
        
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            response = client.chat.completions.create(
                model=model,
                messages=messages
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI API Error: {e}")
            return None
    
    async def transcribe_audio(self, audio_file_path: str) -> Optional[str]:
        """Transcribe audio using Whisper."""
        client = self._get_client()
        if not client:
            return None
        
        try:
            with open(audio_file_path, "rb") as audio_file:
                response = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            return response.text
        except Exception as e:
            print(f"OpenAI Transcription Error: {e}")
            return None


# Singleton instance
openai_service = OpenAIService()
