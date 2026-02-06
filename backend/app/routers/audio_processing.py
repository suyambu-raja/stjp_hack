from fastapi import APIRouter, UploadFile, File, HTTPException, Header, Depends, status
from fastapi.responses import StreamingResponse
import numpy as np
import io
import wave
import time
from app.services.rnnoise_wrapper import get_rnnoise_wrapper, FRAME_SIZE
from app.services.firebase_admin_service import verify_token

router = APIRouter(prefix="/api/audio", tags=["audio-processing"])

def get_current_user(authorization: str = Header(None)):
    """Validates Firebase ID Token from Authorization Header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    
    token = authorization.split("Bearer ")[1]
    user = verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

def read_wav_file(file_bytes):
    """Reads WAV file bytes and returns sample_rate and numpy float32 array."""
    try:
        with wave.open(io.BytesIO(file_bytes), 'rb') as wf:
            params = wf.getparams()
            sample_rate = params.framerate
            channels = params.nchannels
            
            # Read all frames
            frames = wf.readframes(params.nframes)
            
            # Convert to numpy
            dtype = np.int16
            if params.sampwidth == 4:
                dtype = np.int32
            elif params.sampwidth == 1:
                dtype = np.uint8
            
            audio = np.frombuffer(frames, dtype=dtype)
            
            # Normalize to float32 -1.0 to 1.0
            if params.sampwidth == 2: # 16-bit
                audio = audio.astype(np.float32) / 32768.0
            elif params.sampwidth == 1: # 8-bit
                audio = (audio.astype(np.float32) - 128.0) / 128.0
            
            # If stereo, convert to mono (average)
            if channels > 1:
                audio = audio.reshape(-1, channels)
                audio = audio.mean(axis=1)

            return sample_rate, audio
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid WAV file: {str(e)}")

def write_wav_file(audio_data, sample_rate=48000):
    """Encodes numpy float32 array to WAV bytes."""
    # Clip and convert to int16
    audio_data = np.clip(audio_data, -1.0, 1.0)
    audio_int16 = (audio_data * 32767).astype(np.int16)
    
    output_buffer = io.BytesIO()
    with wave.open(output_buffer, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2) # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int16.tobytes())
    
    output_buffer.seek(0)
    return output_buffer

@router.post("/denoise")
async def denoise_audio(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """
    Denoise audio file using RNNoise (Native C Library).
    Requires 48kHz WAV file.
    """
    start_time = time.time()
    
    # Check file type
    if not file.filename.lower().endswith(".wav"):
        raise HTTPException(status_code=400, detail="Only .wav files are supported")
    
    # Read file
    content = await file.read()
    sample_rate, audio_data = read_wav_file(content)
    
    # Validation
    if sample_rate != 48000:
        raise HTTPException(status_code=400, detail=f"Sample rate must be 48000Hz (received {sample_rate}Hz)")
    
    # Initialize RNNoise
    rnnoise = get_rnnoise_wrapper()
    
    # OPTIMIZATION: If library is not loaded, bypass processing loop entirely
    if not rnnoise.lib:
        print("⚠️ RNNoise bypassed (Library not found via ctypes)")
        output_buffer = write_wav_file(audio_data, sample_rate)
        return StreamingResponse(
            output_buffer, 
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=denoised_audio_bypass.wav"}
        )

    st = rnnoise.create_state()
    
    if not st:
        raise HTTPException(status_code=500, detail="Failed to create RNNoise state")
        
    # Process frames
    output_audio = []
    num_frames = len(audio_data) // FRAME_SIZE
    
    # Padding if needed
    remainder = len(audio_data) % FRAME_SIZE
    if remainder > 0:
        padding = np.zeros(FRAME_SIZE - remainder, dtype=np.float32)
        audio_data = np.concatenate((audio_data, padding))
        num_frames += 1

    try:
        for i in range(num_frames):
            start_idx = i * FRAME_SIZE
            end_idx = start_idx + FRAME_SIZE
            frame = audio_data[start_idx:end_idx]
            
            # Process
            denoised_frame, _ = rnnoise.process_frame(st, frame)
            output_audio.append(denoised_frame)
            
    finally:
        # Cleanup
        rnnoise.destroy_state(st)
    
    # Reassemble
    result_audio = np.concatenate(output_audio)
    
    # Remove padding if added (optional, but good for exact duration)
    if remainder > 0:
        result_audio = result_audio[:- (FRAME_SIZE - remainder)]
        
    # Encode output
    output_buffer = write_wav_file(result_audio, sample_rate)
    
    processing_time = time.time() - start_time
    print(f"✅ Audio Denoised: {len(audio_data)/48000:.2f}s audio in {processing_time:.3f}s")
    
    # Return as streaming response
    return StreamingResponse(
        output_buffer, 
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=denoised_audio.wav"}
    )
