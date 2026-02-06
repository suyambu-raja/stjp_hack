# FFmpeg Installation Guide for Windows 10/11

FFmpeg is a powerful command-line tool for converting and streaming audio and video. It is required for many AI media applications (like Whisper, Wav2Lip, Demucs).

Follow these steps to install it properly on your system.

---

## 🛑 Step 1: Download FFmpeg

1.  Open your browser and search for **"ffmpeg download windows"** or go directly to the build site:
    *   **Recommended**: [gyan.dev FFmpeg Builds](https://www.gyan.dev/ffmpeg/builds/)
    *   Alternative: [BtbN GitHub Builds](https://github.com/BtbN/FFmpeg-Builds/releases)

2.  On the **gyan.dev** page, scroll down to the "release builds" section.
3.  Click on the link that sends ends with **`-full_build.zip`** (e.g., `ffmpeg-release-full_build.zip`).
    *   *Note: Do not download the "git" or "essentials" version unless you know you need them. "Full" is safest.*

---

## 📂 Step 2: Extract the Files

1.  Locate the downloaded `.zip` file in your **Downloads** folder.
2.  Right-click the file and select **"Extract All..."**.
3.  Choose a permanent location for FFmpeg. A good choice is the `C:\` drive directly.
    *   Change the destination to: `C:\ffmpeg`
    *   Click **Extract**.

4.  **Rename the folder** (Optional but recommended):
    *   After extraction, you might see a folder with a long name like `ffmpeg-6.0-full_build`.
    *   Rename this folder to just `ffmpeg` so your path is simple: `C:\ffmpeg`.

5.  **Verify the `bin` folder**:
    *   Open the `C:\ffmpeg` folder.
    *   Inside, you should see a subfolder named `bin`.
    *   Open `bin`. You should see `ffmpeg.exe`, `ffplay.exe`, and `ffprobe.exe`.
    *   **Copy the full path to this bin folder**. It should look like:
        > `C:\ffmpeg\bin`

---

## ⚙️ Step 3: Add FFmpeg to Windows PATH

This is the most critical step. It allows you to run `ffmpeg` from any terminal.

1.  Press the **Windows Key** and type **"env"**.
2.  Select **"Edit the system environment variables"** (Control Panel).
3.  In the "System Properties" window, click the **"Environment Variables..."** button (bottom right).
4.  In the **"User variables for [YourName]"** section (top box):
    *   Find the row named **`Path`**.
    *   Select it and click **"Edit..."**.
5.  In the "Edit environment variable" window:
    *   Click the **"New"** button on the right.
    *   **Paste** the path you copied earlier: `C:\ffmpeg\bin`
    *   Click **OK**.
6.  Click **OK** on the previous window.
7.  Click **OK** on the main System Properties window.

---

## ✅ Step 4: Verify Installation

1.  **Close any currently open Command Prompt or PowerShell windows.** (The PATH update usually requires a restart of the terminal).
2.  Open a **New** Command Prompt or PowerShell window:
    *   Press `Win + R`, type `cmd`, press Enter.
3.  Type the following command and press Enter:
    ```cmd
    ffmpeg -version
    ```

**Success Scenario:**
You should see output similar to this:
```text
ffmpeg version 6.0-full_build-www.gyan.dev Copyright (c) 2000-2023 the FFmpeg developers
built with gcc 12.2.0 (Rev10, Built by MSYS2 project)
configuration: --enable-gpl --enable-version3 ...
libavutil      58.  2.100 / 58.  2.100
...
```

**Failure Scenario:**
If you see `'ffmpeg' is not recognized as an internal or external command`, checking the following:
*   Did you close and reopen the terminal?
*   Did you paste the path to the `bin` folder specifically (not just the main folder)?
*   Did you click "OK" on all three Environment Variable windows?

---

## 🐍 Note for Python Users

If you are running Python scripts (like `Wav2Lip` or `setup_wav2lip.py`) that rely on FFmpeg:

*   Python uses the system PATH to find FFmpeg. If `ffmpeg -version` works in `cmd`, it works in Python.
*   If you *still* get "ffmpeg not found" errors in Python:
    *   Restart your IDE (VS Code, Pycharm).
    *   Restart your computer (rarely needed, but fixes stuck variables).

---

## 🚀 Final Check: Media Pipeline

Once FFmpeg is installed, you are ready to use tools like:
*   **Wav2Lip**: For merging audio and video.
*   **Whisper**: For audio transcoding before transcription.
*   **RNNoise**: For converting audio formats.

Go ahead and try generating your lip-synced video!
