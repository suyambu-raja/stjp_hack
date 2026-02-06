
import firebase_admin
from firebase_admin import credentials, auth
from fastapi import WebSocket, HTTPException, status
import os
import json

# Initialize Firebase Admin
try:
    cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase_credentials.json")
    if os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
        print("🔥 Firebase Admin initialized")
    else:
        print(f"⚠️ Firebase credentials not found at {cred_path}. Firebase auth will fail.")
except Exception as e:
    print(f"⚠️ Firebase Admin init error: {e}")

async def get_current_user_ws(websocket: WebSocket, token: str):
    """
    Verify Firebase ID Token for WebSocket connection.
    Returns user dict or None.
    """
    try:
        # If testing with no firebase, allow specific debug token
        if os.getenv("DEBUG") == "True" and token == "debug_token":
            return {"uid": "debug_user", "email": "debug@example.com"}

        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        print(f"❌ Auth Error: {e}")
        return None

def verify_token(token: str):
    try:
        if os.getenv("DEBUG") == "True" and token == "debug_token":
            return {"uid": "debug_user"}
        return auth.verify_id_token(token)
    except:
        return None
