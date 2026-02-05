from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List
import json
from app.services import ai_service
from app.models import ChatRequest, ChatResponse, MessageType

router = APIRouter(prefix="/ws", tags=["websocket"])


class ConnectionManager:
    """Manages WebSocket connections."""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        """Accept and store a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific client."""
        await websocket.send_json(message)
    
    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        for connection in self.active_connections:
            await connection.send_json(message)


manager = ConnectionManager()


@router.websocket("/echolive-chat")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time chat with the EchoLive AI assistant."""
    await manager.connect(websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            msg_type = message_data.get("type", "message")
            content = message_data.get("content", "")
            lang = message_data.get("lang", "en")
            
            # Handle different message types
            if msg_type == "message":
                # Generate AI response
                response_text = await ai_service.chat_response(content, lang)
                
                await manager.send_personal_message({
                    "type": "bot",
                    "content": response_text,
                    "lang": lang
                }, websocket)
            
            elif msg_type == "ai_summary":
                # Handle summarization request
                transcript = message_data.get("transcript", "")
                summary = await ai_service.summarize_conversation(transcript)
                
                await manager.send_personal_message({
                    "type": "bot",
                    "content": f"✨ **Summary**:\n\n{summary}" if summary else "Could not generate summary.",
                    "lang": lang
                }, websocket)
            
            elif msg_type == "polish":
                # Handle text polishing
                polished = await ai_service.polish_text(content)
                
                await manager.send_personal_message({
                    "type": "status",
                    "action": "polished",
                    "content": polished or content
                }, websocket)
            
            elif msg_type == "translate":
                # Handle translation
                target_lang = message_data.get("target_lang", "en")
                translated = await ai_service.translate_text(content, target_lang)
                
                await manager.send_personal_message({
                    "type": "bot",
                    "content": translated or "Translation failed.",
                    "lang": target_lang
                }, websocket)
            
            elif msg_type == "status":
                # Status check
                await manager.send_personal_message({
                    "type": "status",
                    "status": "connected",
                    "gemini_available": ai_service.is_available
                }, websocket)
            
            else:
                # Unknown message type
                await manager.send_personal_message({
                    "type": "bot",
                    "content": f"Received: {msg_type}. Processing...",
                    "lang": lang
                }, websocket)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)
