# WhisperKit Native Offline Transcriber: Participant Documentation

Welcome to the fully offline, privacy-first meeting transcription system. This guide will walk you through setting up WhisperKit on your Mac (M-series chip required). WhisperKit leverages the Apple Neural Engine to transcribe audio blazingly fast without any data ever leaving your laptop.

There are two ways to set this up: an automated way using AntiGravity (an AI coding assistant), and a manual way for those who prefer to compile it themselves.

---

## Approach 1: The Automated Way (Using AntiGravity)

If you have AntiGravity installed in your IDE (like Cursor or VS Code), you can let the AI handle the entire setup.

**Instructions:**
1. Open your workspace folder in your IDE.
2. Open the AntiGravity chat panel.
3. Paste the following prompt exactly as written:

> **AntiGravity Prompt:**
> "I need to set up a fully offline meeting transcriber on my Mac M-series using WhisperKit. Please perform the following steps:
> 1. Clone the repository `https://github.com/argmaxinc/WhisperKit.git` into a folder named `WhisperKit`.
> 2. Navigate into `WhisperKit` and run `make build` to compile the `whisperkit-cli` natively.
> 3. Once compiled, create a Python Gradio interface (`whisperkit_app.py`) that uses `subprocess.run()` to execute the compiled CLI located at `./WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli`. 
> 4. Ensure the Python app uses the `whisper-base` model.
> 5. Make sure the app saves the final transcript as a text file with a `YYYYMMDD` prefix (e.g., `20260515_MeetingTranscript.txt`).
> 6. Install `gradio` if it's not present, and provide me with the command to run the app."

4. Sit back while AntiGravity compiles the native framework and writes the UI for you.

---

## Approach 2: The Manual Way (Without an Agent)

If you prefer to compile and run the system yourself, you will need to use your Mac's Terminal.

### Step 1: Install Dependencies
Open your Terminal and ensure you have `git` and Xcode Command Line Tools installed. If you don't have them, your Mac will prompt you to install them when you run `git`.

### Step 2: Compile WhisperKit
Run the following commands one by one to download and build the WhisperKit CLI:
```bash
git clone https://github.com/argmaxinc/WhisperKit.git
cd WhisperKit
make build
```
*(Note: This process may take a couple of minutes as the Swift package manager downloads and compiles the native ML libraries).*

### Step 3: Run a Test Transcription
Once the build is complete, you can transcribe any audio file (e.g., `audio.wav`) directly from the terminal. 
Run this command from inside the `WhisperKit` folder:

```bash
./.build/arm64-apple-macosx/debug/whisperkit-cli transcribe --audio-path /path/to/your/audio.wav --model whisper-base
```
- On the first run, it will automatically download the optimized CoreML model.
- It will instantly output the transcript to your terminal.

### Step 4 (Optional): Build a UI
If you know Python, you can `pip install gradio` and write a script that calls the above terminal command using `subprocess.run()`, allowing you to use a clean web interface instead of typing terminal commands.
