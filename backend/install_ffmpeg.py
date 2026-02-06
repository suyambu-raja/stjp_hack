import os
import requests
import zipfile
import shutil
import sys
from pathlib import Path

FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
INSTALL_DIR = Path(r"C:\Users\asuya\ffmpeg")
ZIP_PATH = Path("ffmpeg.zip")

def install():
    print(f"🚀 Starting FFmpeg Installation...")
    
    # 1. Download
    print(f"📥 Downloading from {FFMPEG_URL}...")
    try:
        with requests.get(FFMPEG_URL, stream=True) as r:
            r.raise_for_status()
            with open(ZIP_PATH, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        print("✅ Download complete.")
    except Exception as e:
        print(f"❌ Download failed: {e}")
        return

    # 2. Extract
    print("📦 Extracting...")
    try:
        with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
            zip_ref.extractall("temp_ffmpeg")
        print("✅ Extraction complete.")
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        return

    # 3. Move binaries
    print("📂 Installing to target directory...")
    try:
        # Find the bin folder inside extracted structure
        temp_root = Path("temp_ffmpeg")
        bin_dir = None
        for root, dirs, files in os.walk(temp_root):
            if "bin" in dirs:
                bin_dir = Path(root) / "bin"
                break
        
        if not bin_dir:
            print("❌ Could not find 'bin' folder in downloaded zip.")
            return

        # Prepare target
        if INSTALL_DIR.exists():
            print(f"ℹ️ Cleaning existing {INSTALL_DIR}...")
            shutil.rmtree(INSTALL_DIR)
        INSTALL_DIR.mkdir(parents=True)
        
        # Copy bin contents
        target_bin = INSTALL_DIR / "bin"
        shutil.copytree(bin_dir, target_bin)
        
        print(f"✅ Installed to {target_bin}")
        
    except Exception as e:
        print(f"❌ Installation failed: {e}")
        return
    finally:
        # Cleanup
        if os.path.exists("temp_ffmpeg"):
            shutil.rmtree("temp_ffmpeg")
        if os.path.exists(ZIP_PATH):
            os.remove(ZIP_PATH)

if __name__ == "__main__":
    install()
