import requests
import json
import time

URL = "http://localhost:8000/api/grammar/correct-text"
TOKEN = "debug_token" # Using the debug bypass configured in firebase_admin_service

def test_correction():
    print("🚀 Testing Grammar Correction Service...")
    
    payload = {
        "text": "I goed to scholl yesterday and I plays football"
    }
    
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
    
    try:
        print(f"Sending request to {URL}...")
        # High timeout because model might download on first run
        response = requests.post(URL, json=payload, headers=headers, timeout=120)
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ Success!")
            print(f"Original:  {data['original_text']}")
            print(f"Corrected: {data['corrected_text']}")
        else:
            print(f"\n❌ Error {response.status_code}: {response.text}")
            
    except Exception as e:
        print(f"\n❌ Request failed: {e}")

if __name__ == "__main__":
    # Wait a bit for server reload if needed
    time.sleep(2)
    test_correction()
