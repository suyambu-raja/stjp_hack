"""
Unified AI Service - Uses OpenAI or Gemini based on available API keys
"""
from typing import Optional
from app.core import get_settings


class AIService:
    """Unified AI service that works with OpenAI or Gemini."""
    
    def __init__(self):
        self.settings = get_settings()
        self._openai_client = None
        self._gemini_model = None
    
    @property
    def openai_available(self) -> bool:
        return bool(self.settings.openai_api_key)
    
    @property
    def gemini_available(self) -> bool:
        return bool(self.settings.gemini_api_key)
    
    @property
    def is_available(self) -> bool:
        return self.openai_available or self.gemini_available
    
    def _get_openai_client(self):
        if self._openai_client is None and self.openai_available:
            from openai import OpenAI
            self._openai_client = OpenAI(api_key=self.settings.openai_api_key)
        return self._openai_client
    
    def _get_gemini_model(self):
        if self._gemini_model is None and self.gemini_available:
            import google.generativeai as genai
            genai.configure(api_key=self.settings.gemini_api_key)
            self._gemini_model = genai.GenerativeModel('gemini-2.0-flash')
        return self._gemini_model
    
    async def generate_response(
        self, 
        prompt: str, 
        system_instruction: Optional[str] = None
    ) -> Optional[str]:
        """Generate a response using available AI service."""
        
        # Try OpenAI first (since user provided this key)
        if self.openai_available:
            try:
                client = self._get_openai_client()
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"OpenAI Error: {e}")
        
        # Fallback to Gemini
        if self.gemini_available:
            try:
                model = self._get_gemini_model()
                full_prompt = f"{system_instruction}\n\n{prompt}" if system_instruction else prompt
                response = model.generate_content(full_prompt)
                return response.text
            except Exception as e:
                print(f"Gemini Error: {e}")
        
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

Be helpful, concise, and professional. Keep responses brief but informative."""
        
        response = await self.generate_response(user_message, system_instruction)
        return response or "I'm sorry, I couldn't process your request right now. Please try again."
    
    async def summarize_conversation(self, transcript: str) -> Optional[str]:
        """Summarize a conversation transcript."""
        prompt = f"Summarize the following conversation into 3-4 concise bullet points:\n\n{transcript}"
        return await self.generate_response(prompt)
    
    async def polish_text(self, text: str) -> Optional[str]:
        """Polish and improve text."""
        prompt = f"Rewrite this text to be professional and clear. Output ONLY the rewritten text:\n\n\"{text}\""
        return await self.generate_response(prompt)
    
    async def translate_text(self, text: str, target_lang: str) -> Optional[str]:
        """Translate text to target language."""
        prompt = f"Translate to {target_lang}. Output ONLY the translation:\n\n\"{text}\""
        return await self.generate_response(prompt)


# Singleton instance
ai_service = AIService()
