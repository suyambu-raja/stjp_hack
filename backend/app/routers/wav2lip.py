from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, BackgroundTasks
from app.services.firebase_admin_service import verify_token, get_current_user_ws
from app.services.firebase_service import get_firebase_service
from app.services.wav2lip_service import get_wav2lip_service
import shutil
import os
import uuid
from typing import Optional

router = APIRouter(prefix="/api/wav2lip", tags=["wav2lip"])

TEMP_DIR = "temp_wav2lip"
os.makedirs(TEMP_DIR, exist_ok=True)

def verify_auth(token: str):
    # This is a simplifed dependency. In production use Header Depends.
    return verify_token(token)

@router.post("/generate")
async def generate_video(
    background_tasks: BackgroundTasks,
    face: UploadFile = File(...),
    audio: UploadFile = File(...),
    token: str = Form(...), # passed as form data due to file upload limitations in some clients
):
    """
    Generate Lip-Synced Video.
    """
    # Verify Auth
    user = verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid Firebase Token")
        
    uid = user['uid']
    
    # Save Uploads
    request_id = str(uuid.uuid4())
    face_ext = face.filename.split(".")[-1]
    audio_ext = audio.filename.split(".")[-1]
    
    face_path = os.path.join(TEMP_DIR, f"{request_id}_face.{face_ext}")
    audio_path = os.path.join(TEMP_DIR, f"{request_id}_audio.{audio_ext}")
    output_path = os.path.join(TEMP_DIR, f"{request_id}_output.mp4")
    
    with open(face_path, "wb") as buffer:
        shutil.copyfileobj(face.file, buffer)
        
    with open(audio_path, "wb") as buffer:
        shutil.copyfileobj(audio.file, buffer)
        
    # Logic
    service = get_wav2lip_service()
    if not service._available:
        raise HTTPException(status_code=503, detail="Wav2Lip service not installed")
        
    # Generate
    # Note: This is blocking. For production, offload to Celery/Queue.
    # We run it here for simplicity as requested "service".
    success = service.generate_lip_sync(face_path, audio_path, output_path)
    
    if not success:
        cleanup(request_id)
        raise HTTPException(status_code=500, detail="Video Generation Failed")
        
    # Upload to Firebase Storage
    fb = get_firebase_service()
    dest_blob = f"generated_videos/{uid}/{request_id}.mp4"
    upload_result = fb.upload_file(output_path, dest_blob)
    
    # Cleanup background
    background_tasks.add_task(cleanup, request_id)
    
    if upload_result['success']:
        return {
            "status": "success",
            "video_url": upload_result['url'],
            "request_id": request_id
        }
    else:
        raise HTTPException(status_code=500, detail=f"Storage Upload Failed: {upload_result.get('error')}")

def cleanup(req_id):
    # Remove files matching req_id
    for f in os.listdir(TEMP_DIR):
        if f.startswith(req_id):
            try:
                os.remove(os.path.join(TEMP_DIR, f))
            except:
                pass
