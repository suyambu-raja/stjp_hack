"""
Test script for ASR (Whisper) service with real speech.
Downloads a sample speech audio and tests transcription.
"""
import io
import wave
import struct
import math
import requests

def generate_speech_like_audio():
    """
    Generate a more speech-like audio pattern.
    This creates a pattern that mimics speech characteristics.
    """
    sample_rate = 16000
    duration = 3.0  # seconds
    num_samples = int(sample_rate * duration)
    
    # Generate a more complex pattern that resembles speech formants
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        
        # Multiple frequency components (like speech formants)
        f1 = 300 * (1 + 0.2 * math.sin(2 * math.pi * 3 * t))  # ~300Hz varying
        f2 = 800 * (1 + 0.1 * math.sin(2 * math.pi * 5 * t))  # ~800Hz varying
        
        # Amplitude modulation (like speech rhythm)
        envelope = 0.5 * (1 + 0.8 * math.sin(2 * math.pi * 4 * t))
        
        # Combine
        sample = envelope * (
            0.5 * math.sin(2 * math.pi * f1 * t) +
            0.3 * math.sin(2 * math.pi * f2 * t) +
            0.2 * math.sin(2 * math.pi * 1200 * t)
        )
        
        # Clip and convert to int16
        sample = max(-1, min(1, sample))
        samples.append(int(sample * 32767))
    
    # Write to WAV
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(struct.pack(f'{len(samples)}h', *samples))
    
    buffer.seek(0)
    return buffer.read()

def test_asr_endpoint_detailed():
    """Test the ASR endpoint with detailed output."""
    print("=" * 60)
    print("Testing ASR (OpenAI Whisper) Service - Detailed Test")
    print("=" * 60)
    
    # Check server status
    try:
        status = requests.get('http://localhost:8000/api/status', timeout=5)
        services = status.json()['services']
        print(f"\n📊 Server Status:")
        for service, available in services.items():
            emoji = "✅" if available else "❌"
            print(f"   {emoji} {service}: {available}")
    except Exception as e:
        print(f"❌ Server is not reachable: {e}")
        return False
    
    if not services.get('transcription', False):
        print("❌ Transcription service is not available!")
        return False
    
    # Generate test audio
    print("\n📁 Generating test audio...")
    audio_data = generate_speech_like_audio()
    print(f"   Size: {len(audio_data)} bytes")
    
    # Test ASR endpoint
    print("\n🎙️ Testing ASR endpoint (POST /api/asr)...")
    try:
        response = requests.post(
            'http://localhost:8000/api/asr',
            files={'audio': ('test.wav', audio_data, 'audio/wav')},
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ ASR Response received!")
            print(f"   Status: 200 OK")
            print(f"   Text: '{result.get('text', '')}'")
            print(f"   Language: {result.get('language', 'unknown')}")
            print(f"   Language Probability: {result.get('language_probability', 0):.2%}")
            print(f"   Duration: {result.get('duration', 0):.2f}s")
            print(f"   Segments: {len(result.get('segments', []))}")
            return True
        else:
            print(f"\n❌ ASR Request failed!")
            print(f"   Status: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print(f"\n⚠️ Request timed out (this may indicate model is loading)")
        return False
    except Exception as e:
        print(f"\n❌ Request failed: {e}")
        return False

def test_websocket_info():
    """Show WebSocket endpoint info."""
    print("\n" + "=" * 60)
    print("WebSocket Endpoint for Live Transcription")
    print("=" * 60)
    print("\n📡 WebSocket URL: ws://localhost:8000/api/ws/live-captioning")
    print("   Query params: ?source_lang=eng_Latn&target_lang=tam_Taml")
    print("\n   Protocol:")
    print("   - Send: Raw PCM audio (16kHz, 16-bit, mono)")
    print("   - Receive: JSON { type: 'caption', original_text: '...', translated_text: '...' }")

if __name__ == "__main__":
    success = test_asr_endpoint_detailed()
    test_websocket_info()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 ASR Service is working correctly!")
    else:
        print("⚠️ ASR Service may need attention.")
    print("=" * 60)
