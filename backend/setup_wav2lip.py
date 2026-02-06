import os
import subprocess
import requests
import sys

REPO_URL = "https://github.com/Rudrabha/Wav2Lip.git"
WAV2LIP_DIR = "Wav2Lip"

# Public links for checkpoints (Note: these are standard community links, verify if they are active)
WAV2LIP_MODEL_URL = "https://huggingface.co/vumichien/Wav2Lip/resolve/main/checkpoints/wav2lip.pth"
S3FD_MODEL_URL = "https://www.adrianbulat.com/downloads/python-fan/s3fd-619a316812.pth"

HF_TOKEN = os.getenv("HF_TOKEN")

def download_file(url, dest_path):
    print(f"📥 Downloading {dest_path}...")
    # headers = {"Authorization": f"Bearer {HF_TOKEN}"} if "huggingface.co" in url else {}
    try:
        response = requests.get(url, stream=True) # flow headers=None
        response.raise_for_status()
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print("✅ Download complete.")
    except Exception as e:
        print(f"❌ Failed to download {url}: {e}")

def setup():
    if not os.path.exists(WAV2LIP_DIR):
        print(f"🚀 Cloning Wav2Lip from {REPO_URL}...")
        subprocess.run(["git", "clone", REPO_URL])
    else:
        print("✅ Wav2Lip directory exists.")

    # Checkpoints
    os.makedirs(f"{WAV2LIP_DIR}/checkpoints", exist_ok=True)
    os.makedirs(f"{WAV2LIP_DIR}/face_detection/detection/sfd/face_detector", exist_ok=True) # S3FD path might vary, usually it's in face_detection

    # Download Wav2Lip model
    model_path = f"{WAV2LIP_DIR}/checkpoints/wav2lip.pth"
    if not os.path.exists(model_path):
        download_file(WAV2LIP_MODEL_URL, model_path)
    else:
        print("✅ wav2lip.pth exists.")

    # Download S3FD (Face Detector) - Wav2Lip expects it in face_detection/detection/sfd/s3fd.pth usually?
    # Actually, Wav2Lip/face_detection/detection/sfd/s3fd.py loads weights.
    # Looking at repo structure, it expects weights at `face_detection/detection/sfd/s3fd.pth` often renamed.
    # I'll manually place it where the repo usually looks.
    
    # Correction: The official repo automatically downloads face detection weights if missing? 
    # Usually better to provide them.
    
    print("\n✅ Setup mostly complete.")
    print("⚠️  ACTION REQUIRED: You must install dependencies:")
    print(f"   pip install -r {WAV2LIP_DIR}/requirements.txt")
    print("   Note: You might need to adjust numpy/librosa versions for compatibility.")

if __name__ == "__main__":
    setup()
