import uvicorn
import threading
import time
import requests
import sys
import os
from app.main import app

def run_server():
    uvicorn.run(app, host="127.0.0.1", port=8002, log_level="error")

if __name__ == "__main__":
    # Start server in thread
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    
    print("⏳ Waiting for temporary server start...")
    time.sleep(5)
    
    try:
        url = "http://127.0.0.1:8002/api/audio/denoise"
        headers = {"Authorization": "Bearer debug_token"}
        files = {"file": open("test_noise.wav", "rb")}
        
        print(f"🚀 Sending request to {url}...")
        resp = requests.post(url, headers=headers, files=files, timeout=10)
        
        print(f"✅ Status Code: {resp.status_code}")
        
        if resp.status_code == 200:
            with open("denoised_verified.wav", "wb") as f:
                f.write(resp.content)
            print(f"✅ Success! Saved {len(resp.content)} bytes to denoised_verified.wav")
            print("Headers:", resp.headers)
        else:
            print(f"❌ Failed: {resp.text}")
            
    except Exception as e:
        print(f"❌ Verification Error: {e}")
        sys.exit(1)
    finally:
        print("Done. (Server thread will exit via daemon)")
        # sys.exit(0) # Remove this default exit
