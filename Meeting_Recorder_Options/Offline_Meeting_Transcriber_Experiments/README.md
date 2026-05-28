# 🎙️ Offline Meeting Transcriber (Apple Silicon)

**A fully offline, blazing-fast meeting transcription tool built natively for Mac M-series chips.**

[![Platform](https://img.shields.io/badge/Platform-macOS%20%28Apple%20Silicon%29-white.svg)](https://apple.com/mac)
[![Framework](https://img.shields.io/badge/Framework-WhisperKit%20%2B%20CoreML-orange.svg)](https://github.com/argmaxinc/WhisperKit)
[![Privacy](https://img.shields.io/badge/Privacy-100%25%20Offline-success.svg)](#)

## 🔒 The Key Problem: Data Confidentiality

In today's professional landscape, uploading sensitive meeting audio to cloud APIs (like OpenAI, Google, or AWS) poses a massive data confidentiality risk. Government officials, healthcare providers, and enterprise leaders need a way to accurately transcribe meetings **without a single byte of audio ever leaving their laptop**.

This project solves that problem. By leveraging the **Apple Neural Engine (ANE)** natively via `WhisperKit`, we achieve near real-time, highly accurate transcription using OpenAI's Whisper models—all entirely offline, on your own hardware.

---

## ✨ Features
- **100% Offline Processing**: Complete data privacy. No network connection required after initial setup.
- **Lightning Fast**: Bypasses the CPU/GPU and runs directly on the Apple Neural Engine. A 1-minute audio clip takes ~5-7 seconds to transcribe.
- **Native Mac UI**: Includes a lightweight, dependency-free `Tkinter` GUI that works out of the box on macOS.
- **No Python Dependency Hell**: Avoids `PyTorch`, `CTranslate2`, and `ffmpeg` compilation issues by using native Swift binaries under the hood.

---

## 🚀 Getting Started

### Prerequisites
- An Apple Silicon Mac (M1, M2, M3, M4).
- macOS Command Line Tools (`git` and `swift`).
- Python 3.x (comes pre-installed on modern macOS).

### 1. Installation & Compilation
Because this tool uses native Apple ML libraries, you need to compile the core engine once. Open your terminal and run:

```bash
# 1. Clone this repository
git clone https://github.com/Preetdeep/offline-transcripts.git
cd offline-transcripts

# 2. Clone the WhisperKit engine
git clone https://github.com/argmaxinc/WhisperKit.git

# 3. Compile the native Swift binary (this takes ~2 minutes)
cd WhisperKit
make build
cd ..
```

### 2. Running the Interface
Once compiled, you can launch the native macOS interface. 

You can either double-click the included `Launch_WhisperKit_UI.command` file from Finder, or run the following in your terminal:
```bash
python3 mac_transcriber_ui.py
```

1. Click **Select Audio File & Transcribe**.
2. Select your meeting audio file (`.wav`, `.mp3`, `.m4a`).
3. The Apple Neural Engine will instantly process the file. On the first run, it will silently download the optimized CoreML `whisper-base` model.
4. The transcript will appear on the screen and automatically save to your folder with a date prefix (e.g., `20260515_MeetingTranscript.txt`).

---

## 🛠️ Architecture
- **Engine**: [WhisperKit](https://github.com/argmaxinc/WhisperKit) (Swift/CoreML)
- **Model**: `openai/whisper-base` (Optimized for ANE)
- **Interface**: Python 3 `tkinter` (Native macOS UI, zero pip installs)

## 📝 License & Acknowledgements
Built on top of Argmax's incredible WhisperKit and OpenAI's Whisper models. Designed specifically for environments where data security is non-negotiable.
