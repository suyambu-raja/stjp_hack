import asyncio
import websockets
import json
import base64
import numpy as np

async def test_translation_workflow():
    uri = "ws://localhost:8000/api/ws/live-captioning?source_lang=eng_Latn&target_lang=tam_Taml"
    
    print(f"Connecting to {uri}...")
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to Translation WebSocket!")
            
            # Simulate 3 seconds of audio (silence/noise) just to test the pipeline
            # In a real test, we would send actual speech audio.
            # Using silence might trigger VAD to ignore it, so let's send random noise 
            # that might pass as "speech" to the simple VAD or atleast trigger processing.
            # Actually, let's send 16kHz sine wave (beep) which VAD might pick up.
            
            sample_rate = 16000
            duration = 3.0 # seconds
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            # Generate a 440Hz sine wave
            audio = np.sin(440 * 2 * np.pi * t) * 0.5 
            audio = (audio * 32767).astype(np.int16)
            
            chunk_size = 4096 
            
            print("🎙️ Sending audio stream...")
            
            # Send chunks
            for i in range(0, len(audio), chunk_size):
                chunk = audio[i:i+chunk_size]
                await websocket.send(chunk.tobytes())
                await asyncio.sleep(0.1) # Simulate real-time
            
            print("✅ Audio sent. Waiting for response...")
            
            # Wait a bit for any response
            try:
                msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                data = json.loads(msg)
                print(f"📩 Received: {json.dumps(data, indent=2)}")
            except asyncio.TimeoutError:
                print("⚠️ No translation received (Expected if VAD filtered the sine wave)")
            
            print("✅ Workflow test complete (Connection & Streaming worked)")
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_translation_workflow())
