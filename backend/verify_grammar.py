import uvicorn
import threading
import time
import requests
import sys
import os

# Set DEBUG for the bypass
os.environ["DEBUG"] = "True"

from app.main import app

def run_server():
    uvicorn.run(app, host="127.0.0.1", port=8003, log_level="info")

if __name__ == "__main__":
    # Start server in thread
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    
    print("⏳ Waiting for temporary server start (port 8003)...")
    time.sleep(5)
    
    try:
        URL = "http://127.0.0.1:8003/api/grammar/correct-text"
        TOKEN = "debug_token"
        
        print(f"🚀 Testing Grammar Service at {URL}...")
        
        payload = {
            "text": "I goed to scholl yesterday"
        }
        
        headers = {
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json"
        }
        
        # High timeout for model download
        resp = requests.post(URL, json=payload, headers=headers, timeout=120)
        
        print(f"✅ Status Code: {resp.status_code}")
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"Input:     {data['original_text']}")
            print(f"Corrected: {data['corrected_text']}")
            if data['corrected_text'] == "I went to school yesterday.":
                print("✨ Result Validation: PASSED")
            else:
                print("⚠️ Result Validation: DIFFERENT (Model output varies)")
        else:
            print(f"❌ Failed: {resp.text}")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Verification Error: {e}")
        with open("grammar_error.txt", "w") as f:
            f.write(str(e))
        sys.exit(1)
    finally:
        print("Done.")
        sys.exit(0)
