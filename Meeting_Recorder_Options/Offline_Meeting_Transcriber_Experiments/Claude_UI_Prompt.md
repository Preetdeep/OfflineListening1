# Claude Prompt for UI Development

*Copy everything below the line and paste it into Claude to have it build the final UI for you.*

---

**Prompt:**

I need you to build a clean, functional Python user interface (preferably using Gradio, Streamlit, or PyQt) for an offline meeting transcriber I have built on my Mac M4.

**The Backend (Already Built & Working):**
I am using a native Swift compilation of `WhisperKit` which runs directly on the Apple Neural Engine. It is lightning-fast and completely offline. 
The compiled binary is located at: 
`./WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli`

**How to call the backend:**
In your Python script, you must use `subprocess` to call the CLI like this:
```python
cmd = [
    "./WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli",
    "transcribe",
    "--audio-path", path_to_recorded_audio_file,
    "--model", "whisper-base"
]
result = subprocess.run(cmd, capture_output=True, text=True, check=True)
transcript = result.stdout
```

**UI Requirements:**
1. **Audio Recording:** The interface MUST allow me to click a "Record" button to capture my meeting live using the laptop's microphone, and then click "Stop".
2. **Audio Upload (Fallback):** It should also allow me to upload an existing audio file if I prefer.
3. **Execution:** Once the audio is recorded or uploaded, it should automatically trigger the `subprocess` command above.
4. **Saving:** The script must take the `result.stdout` (the transcript) and save it to a local text file with the current date prefix (e.g., `20260515_MeetingTranscript.txt`).
5. **Display:** Show the final text on the screen.

**Environment Notes:**
- I am on an Apple Silicon M4 Mac.
- Please write the complete, robust Python code for this UI and provide instructions on how to run it. If you choose a web-based framework like Gradio, please ensure you configure it so it doesn't crash on `localhost` network checks (e.g., set `server_name="127.0.0.1"` explicitly if needed).
