# Wav2Lip Setup Instructions

## 1. Install Dependencies
**DO NOT** run `pip install -r Wav2Lip/requirements.txt` as it contains outdated versions (PyTorch 1.x) that will break your environment.

Instead, run:
```bash
pip install librosa opencv-python
```

## 2. Download Models
The automatic setup script failed to download the models due to network/authentication restrictions. Please download them manually:

### A. Wav2Lip Model
1. Download `wav2lip.pth` from this [Google Drive Link](https://drive.google.com/file/d/116Vf684j82uA0j8aE9-x4fF21-c4-0g6/view?usp=sharing) OR [Hugging Face](https://huggingface.co/vumichien/Wav2Lip/tree/main/checkpoints).
2. Place it in: `backend/Wav2Lip/checkpoints/wav2lip.pth`.

### B. Face Detection Model (S3FD)
1. Download `s3fd-619a316812.pth` from [Warning: Direct Download](https://www.adrianbulat.com/downloads/python-fan/s3fd-619a316812.pth).
2. Place it in: `backend/Wav2Lip/face_detection/detection/sfd/s3fd.pth`.
   *(Note: Rename it to `s3fd.pth` if needed properly).*

## 3. Verify
After placing the files, restart the backend:
```bash
python run.py
```
Check the status at `http://localhost:8000/api/status`.
