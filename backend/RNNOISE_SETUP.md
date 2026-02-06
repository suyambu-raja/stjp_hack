# RNNoise Audio Processing Setup

## Overview
This service implements real-time noise suppression using the RNNoise library (Native C).
It exposes a REST endpoint `/api/audio/denoise` that accepts WAV files, processes them in 10ms chunks using the RNNoise model, and returns cleaned audio.

## Prerequisites
- **Python 3.8+**
- **Numpy** (`pip install numpy`)
- **RNNoise Shared Library** (`librnnoise.so` or `librnnoise.dll`)

## Installation (Windows)
Since RNNoise is a native Linux/C library, you must compile it for Windows or use WSL.

### Option 1: Use Pre-compiled DLL
1. Find a compiled `librnnoise.dll` (standard build).
2. Place it in the `backend/` root directory.
3. Restart the server.

### Option 2: Compile from Source (Advanced)
1. Clone the repo: `git clone https://github.com/xiph/rnnoise.git`
2. Use MSVC or MinGW to build the shared library using the simplified sources:
   - `src/denoise.c`
   - `src/rnn.c`
   - `src/rnn_data.c`
   - `src/pitch.c`
   - `src/kiss_fft.c`
   - `src/celt_lpc.c`
3. Output `librnnoise.dll`.

## Usage
**Endpoint:** `POST /api/audio/denoise`
**Headers:** `Authorization: Bearer <FIREBASE_ID_TOKEN>`
**Body:** `multipart/form-data` with key `file` (WAV format, 48kHz).

### Example Request (Python)
```python
import requests

url = "http://localhost:8000/api/audio/denoise"
headers = {"Authorization": "Bearer YOUR_TOKEN"}
files = {"file": open("input.wav", "rb")}

response = requests.post(url, headers=headers, files=files)

with open("output.wav", "wb") as f:
    f.write(response.content)
```

## Troubleshooting
- **"RNNoise library NOT loaded"**: The server could not find the DLL/SO file. It is running in "Bypass Mode" (returning input audio unchanged) to prevent crashes.
- **"Sample rate must be 48000Hz"**: RNNoise is hardcoded for 48kHz. Please resample your audio before uploading.
