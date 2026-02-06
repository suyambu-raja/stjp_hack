"""
Firebase Integration Service
============================
This module provides Firebase Admin SDK integration for:
- User authentication (ID token verification)
- Firestore database operations (translation logging)

Setup Requirements:
1. Create a Firebase project at https://console.firebase.google.com
2. Go to Project Settings > Service Accounts
3. Click "Generate new private key" to download the credentials JSON
4. Save the file as 'firebase-credentials.json' in the backend directory
   OR set the FIREBASE_CREDENTIALS_PATH environment variable
   OR set individual FIREBASE_* environment variables
"""

import os
import json
from typing import Optional, Dict, Any
from datetime import datetime
from functools import lru_cache

# Firebase Admin SDK imports
try:
    import firebase_admin
    from firebase_admin import credentials, firestore, auth, storage
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False
    print("⚠️ firebase-admin not installed. Firebase features will be disabled.")


class FirebaseService:
    """
    Firebase service for authentication and Firestore operations.
    
    Handles:
    - Firebase Admin SDK initialization
    - ID token verification for authenticated requests
    - Translation logging to Firestore
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize Firebase Admin SDK."""
        if self._initialized:
            return
            
        self.app = None
        self.db = None
        self._is_initialized = False
        self._initialized = True
        
    def initialize(self, credentials_path: Optional[str] = None) -> bool:
        """
        Initialize Firebase Admin SDK with credentials.
        
        Args:
            credentials_path: Path to Firebase service account JSON file.
                            If None, reads from FIREBASE_CREDENTIALS_PATH env var
                            or looks for 'firebase-credentials.json' in backend dir.
        
        Returns:
            True if initialization successful, False otherwise.
        """
        if not FIREBASE_AVAILABLE:
            print("❌ Firebase Admin SDK not available. Install with: pip install firebase-admin")
            return False
        
        if self._is_initialized:
            print("ℹ️ Firebase already initialized")
            return True
        
        try:
            # Try to find credentials
            cred = None
            
            # Method 1: Explicit path
            if credentials_path and os.path.exists(credentials_path):
                cred = credentials.Certificate(credentials_path)
                print(f"✅ Using Firebase credentials from: {credentials_path}")
            
            # Method 2: Environment variable path
            elif os.getenv("FIREBASE_CREDENTIALS_PATH"):
                cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH")
                if os.path.exists(cred_path):
                    cred = credentials.Certificate(cred_path)
                    print(f"✅ Using Firebase credentials from env: {cred_path}")
            
            # Method 3: Default location
            elif os.path.exists("firebase-credentials.json"):
                cred = credentials.Certificate("firebase-credentials.json")
                print("✅ Using Firebase credentials from: firebase-credentials.json")
            
            # Method 4: Environment variables for individual fields
            elif all([
                os.getenv("FIREBASE_PROJECT_ID"),
                os.getenv("FIREBASE_PRIVATE_KEY"),
                os.getenv("FIREBASE_CLIENT_EMAIL")
            ]):
                cred_dict = {
                    "type": "service_account",
                    "project_id": os.getenv("FIREBASE_PROJECT_ID"),
                    "private_key": os.getenv("FIREBASE_PRIVATE_KEY").replace("\\n", "\n"),
                    "client_email": os.getenv("FIREBASE_CLIENT_EMAIL"),
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
                cred = credentials.Certificate(cred_dict)
                print("✅ Using Firebase credentials from environment variables")
            
            else:
                print("⚠️ No Firebase credentials found. Firebase features disabled.")
                print("   To enable Firebase:")
                print("   1. Create firebase-credentials.json in the backend directory")
                print("   2. OR set FIREBASE_CREDENTIALS_PATH environment variable")
                print("   3. OR set FIREBASE_PROJECT_ID, FIREBASE_PRIVATE_KEY, FIREBASE_CLIENT_EMAIL")
                return False
            
            # Initialize Firebase app
            self.app = firebase_admin.initialize_app(cred)
            
            # Initialize Firestore client
            self.db = firestore.client()
            
            self._is_initialized = True
            print("✅ Firebase Admin SDK initialized successfully")
            
            return True
            
        except Exception as e:
            print(f"❌ Firebase initialization failed: {e}")
            return False
    
    @property
    def is_initialized(self) -> bool:
        """Check if Firebase is properly initialized."""
        return self._is_initialized
    
    def verify_id_token(self, id_token: str) -> Dict[str, Any]:
        """
        Verify a Firebase ID token from the client.
        
        Args:
            id_token: The Firebase ID token from the client.
        
        Returns:
            Dictionary with:
                - success: bool
                - user_id: str (if successful)
                - email: str (if successful)
                - decoded_token: dict (full decoded token if successful)
                - error: str (if failed)
        """
        if not self._is_initialized:
            return {
                "success": False,
                "error": "Firebase not initialized"
            }
        
        if not id_token:
            return {
                "success": False,
                "error": "No ID token provided"
            }
        
        try:
            # Verify the ID token
            decoded_token = auth.verify_id_token(id_token)
            
            return {
                "success": True,
                "user_id": decoded_token.get("uid"),
                "email": decoded_token.get("email"),
                "name": decoded_token.get("name"),
                "picture": decoded_token.get("picture"),
                "decoded_token": decoded_token
            }
            
        except auth.ExpiredIdTokenError:
            return {
                "success": False,
                "error": "ID token has expired. Please sign in again."
            }
        except auth.RevokedIdTokenError:
            return {
                "success": False,
                "error": "ID token has been revoked. Please sign in again."
            }
        except auth.InvalidIdTokenError as e:
            return {
                "success": False,
                "error": f"Invalid ID token: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Token verification failed: {str(e)}"
            }
    
    def log_translation(
        self,
        user_id: str,
        source_lang: str,
        target_lang: str,
        input_text: str,
        translated_text: str,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Log a translation request to Firestore.
        
        Args:
            user_id: Firebase user ID
            source_lang: Source language code
            target_lang: Target language code
            input_text: Original text
            translated_text: Translated text
            success: Whether translation was successful
            error_message: Error message if translation failed
        
        Returns:
            Dictionary with success status and document ID.
        """
        if not self._is_initialized or not self.db:
            return {
                "success": False,
                "error": "Firestore not initialized"
            }
        
        try:
            # Create translation log document
            log_data = {
                "user_id": user_id,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "input_text": input_text,
                "translated_text": translated_text if success else None,
                "success": success,
                "error_message": error_message,
                "timestamp": firestore.SERVER_TIMESTAMP,
                "created_at": datetime.utcnow().isoformat()
            }
            
            # Add to Firestore
            doc_ref = self.db.collection("translation_logs").add(log_data)
            
            return {
                "success": True,
                "document_id": doc_ref[1].id
            }
            
        except Exception as e:
            print(f"❌ Failed to log translation: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_user_translation_history(
        self,
        user_id: str,
        limit: int = 50
    ) -> Dict[str, Any]:
        """
        Get translation history for a user.
        
        Args:
            user_id: Firebase user ID
            limit: Maximum number of records to return
        
        Returns:
            Dictionary with translations list.
        """
        if not self._is_initialized or not self.db:
            return {
                "success": False,
                "error": "Firestore not initialized"
            }
        
        try:
            # Query translations for user
            translations_ref = self.db.collection("translation_logs")
            query = (
                translations_ref
                .where("user_id", "==", user_id)
                .order_by("timestamp", direction=firestore.Query.DESCENDING)
                .limit(limit)
            )
            
            results = []
            for doc in query.stream():
                data = doc.to_dict()
                data["id"] = doc.id
                results.append(data)
            
            return {
                "success": True,
                "translations": results,
                "count": len(results)
            }
            
        except Exception as e:
            print(f"❌ Failed to get translation history: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def upload_file(self, local_path: str, destination_path: str) -> Dict[str, Any]:
        """
        Upload a file to Firebase Storage.
        """
        if not self._is_initialized:
            return {"success": False, "error": "Firebase not initialized"}
        
        try:
            bucket = storage.bucket()
            blob = bucket.blob(destination_path)
            blob.upload_from_filename(local_path)
            blob.make_public() # Optional: Make public or use signed URL
            
            return {
                "success": True, 
                "url": blob.public_url,
                "path": destination_path
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


# ============================================================================
# Singleton accessor function
# ============================================================================
@lru_cache(maxsize=1)
def get_firebase_service() -> FirebaseService:
    """
    Get the singleton Firebase service instance.
    
    Returns:
        FirebaseService singleton instance.
    """
    return FirebaseService()
