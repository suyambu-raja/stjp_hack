import os
import sys
import torch
import cv2
import numpy as np
import subprocess
import time
import uuid
from typing import Optional

# Path to cloned repo
WAV2LIP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Wav2Lip")

class Wav2LipService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.model = None
        self.detector = None
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self._initialized = True
        self._available = False
        
        # Check availability
        if os.path.exists(WAV2LIP_PATH):
            self._available = True
            # Add to path to import modules
            if WAV2LIP_PATH not in sys.path:
                sys.path.append(WAV2LIP_PATH)
        else:
            print("⚠️ Wav2Lip repository not found. Run setup_wav2lip.py.")
    
    def load_model(self):
        if not self._available:
            return False
        
        if self.model:
            return True
            
        try:
            print(f"📥 Loading Wav2Lip on {self.device}...")
            from models import Wav2Lip
            
            checkpoint_path = os.path.join(WAV2LIP_PATH, "checkpoints", "wav2lip.pth")
            if not os.path.exists(checkpoint_path):
                print(f"❌ Checkpoint missing: {checkpoint_path}")
                return False
                
            checkpoint = torch.load(checkpoint_path, map_location=self.device)
            self.model = Wav2Lip()
            self.model.load_state_dict(checkpoint['state_dict'])
            self.model = self.model.to(self.device).eval()
            
            print("✅ Wav2Lip model loaded.")
            return True
        except ImportError as e:
            print(f"❌ Failed to import Wav2Lip modules: {e}")
            return False
        except Exception as e:
            print(f"❌ Unknown error loading Wav2Lip: {e}")
            return False

    def generate_lip_sync(self, face_path: str, audio_path: str, output_path: str) -> bool:
        """
        Generate lip-synced video using subprocess invocation of the original inference.py.
        Reason: Porting the entire preprocessing (detection, mels, etc) into this file 
        is complex and error-prone. Calling the script is robust.
        """
        if not self._available:
            raise RuntimeError("Wav2Lip not installed")
        
        inference_script = os.path.join(WAV2LIP_PATH, "inference.py")
        checkpoint_path = os.path.join(WAV2LIP_PATH, "checkpoints", "wav2lip.pth")
        
        cmd = [
            sys.executable, inference_script,
            "--checkpoint_path", checkpoint_path,
            "--face", face_path,
            "--audio", audio_path,
            "--outfile", output_path,
            "--nosmooth" # Often better results
        ]
        
        # If CPU, might need flags? inference.py auto-detects cuda.
        
        print(f"🎬 Running Wav2Lip inference...")
        t0 = time.time()
        
        try:
            # Run inference
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            print(f"✅ Wav2Lip finished in {time.time()-t0:.2f}s")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Wav2Lip Execution Failed: {e.stderr}")
            return False

_service = None
def get_wav2lip_service():
    global _service
    if not _service:
        _service = Wav2LipService()
    return _service
