"""
In-Memory Database Service
==========================
Handles all data storage in Python memory without requiring SQL or Firebase.
Data includes:
- Users
- Chat History
- Translation Logs
"""

import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime

@dataclass
class User:
    id: int
    email: str
    name: str
    hashed_password: str
    mobile: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool = True
    created_at: float = field(default_factory=time.time)

@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: float = field(default_factory=time.time)

@dataclass
class ChatThread:
    id: int
    user_id: Optional[int]
    title: str
    messages: List[Dict[str, Any]]
    created_at: float = field(default_factory=time.time)

@dataclass
class TranslationLog:
    id: int
    user_id: Optional[int]
    source_lang: str
    target_lang: str
    source_text: str
    translated_text: Optional[str]
    success: bool
    error_message: Optional[str]
    timestamp: float = field(default_factory=time.time)

class MemoryDB:
    """Singleton class for in-memory data storage."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_db()
        return cls._instance
    
    def _init_db(self):
        """Initialize empty storage."""
        self.users: Dict[int, User] = {}
        self.users_by_email: Dict[str, User] = {}
        self.chat_threads: Dict[int, ChatThread] = {}
        self.translation_logs: List[TranslationLog] = []
        
        # Counters for IDs
        self._user_counter = 1
        self._chat_counter = 1
        self._translation_counter = 1
        
        print("📁 In-Memory Database initialized (No SQL, No Firebase)")

    # User Operations
    def create_user(self, email: str, name: str, hashed_password: str, mobile: Optional[str] = None) -> User:
        user = User(
            id=self._user_counter,
            email=email,
            name=name,
            hashed_password=hashed_password,
            mobile=mobile
        )
        self.users[user.id] = user
        self.users_by_email[email] = user
        self._user_counter += 1
        return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        return self.users_by_email.get(email)

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        return self.users.get(user_id)

    # Chat Operations
    def create_chat_thread(self, user_id: Optional[int], title: str, messages: List[Dict[str, Any]]) -> ChatThread:
        thread = ChatThread(
            id=self._chat_counter,
            user_id=user_id,
            title=title,
            messages=messages
        )
        self.chat_threads[thread.id] = thread
        self._chat_counter += 1
        return thread

    # Translation Operations
    def log_translation(self, user_id: Optional[int], source_lang: str, target_lang: str, 
                        source_text: str, translated_text: Optional[str], 
                        success: bool, error_message: Optional[str] = None) -> TranslationLog:
        log = TranslationLog(
            id=self._translation_counter,
            user_id=user_id,
            source_lang=source_lang,
            target_lang=target_lang,
            source_text=source_text,
            translated_text=translated_text,
            success=success,
            error_message=error_message
        )
        self.translation_logs.append(log)
        self._translation_counter += 1
        return log

    def get_user_history(self, user_id: int, limit: int = 50) -> List[TranslationLog]:
        user_logs = [log for log in self.translation_logs if log.user_id == user_id]
        return sorted(user_logs, key=lambda x: x.timestamp, reverse=True)[:limit]

# Singleton accessor
_db = MemoryDB()

def get_memory_db() -> MemoryDB:
    return _db
