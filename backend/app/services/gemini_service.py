import google.generativeai as genai
from typing import Optional
from app.core import get_settings


class GeminiService:
    """Service for interacting with Google's Gemini API."""
    
    def __init__(self):
        self.settings = get_settings()
        self._model = None
        self._configured = False
    
    def _configure(self):
        """Configure the Gemini API client."""
        if not self._configured and self.settings.gemini_api_key:
            genai.configure(api_key=self.settings.gemini_api_key)
            self._model = genai.GenerativeModel('gemini-2.0-flash')
            self._configured = True
    
    @property
    def is_available(self) -> bool:
        """Check if Gemini API is available."""
        return bool(self.settings.gemini_api_key)
    
    async def generate_response(
        self, 
        prompt: str, 
        system_instruction: Optional[str] = None
    ) -> Optional[str]:
        """Generate a response using Gemini API."""
        if not self.is_available:
            return None
        
        try:
            self._configure()
            
            if system_instruction:
                full_prompt = f"{system_instruction}\n\nUser: {prompt}"
            else:
                full_prompt = prompt
            
            response = self._model.generate_content(full_prompt)
            return response.text
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return None
    
    async def chat_response(self, user_message: str, lang: str = "en") -> str:
        """Generate a chat response for the EchoLive assistant."""
        system_instruction = """You are StudyHub AI, an intelligent assistant for EchoLive - 
a platform for live captioning, speech translation, and voice cloning. 
You help users with:
- Live event captioning and transcription
- Real-time speech translation across languages
- Voice cloning and audio processing
- Video upload and processing

Be helpful, concise, and professional. If asked about features not yet implemented,
politely explain they are coming soon."""
        
        response = await self.generate_response(user_message, system_instruction)
        return response or "I'm sorry, I couldn't process your request right now. Please try again."
    
    async def summarize_conversation(self, transcript: str) -> Optional[str]:
        """Summarize a conversation transcript."""
        prompt = f"""Summarize the following conversation into 3-4 concise, 
professional bullet points:

{transcript}"""
        return await self.generate_response(prompt)
    
    async def polish_text(self, text: str) -> Optional[str]:
        """Polish and improve text for professional use."""
        prompt = f"""Rewrite the following text to be professional, clear, and concise 
for a live event caption or question. Output ONLY the rewritten text:

"{text}"""
        return await self.generate_response(prompt)
    
    async def translate_text(self, text: str, target_lang: str) -> Optional[str]:
        """Translate text to the target language."""
        prompt = f"""Translate the following text to {target_lang}. 
Output ONLY the translation, nothing else:

"{text}"""
        return await self.generate_response(prompt)


# Singleton instance
gemini_service = GeminiService()
