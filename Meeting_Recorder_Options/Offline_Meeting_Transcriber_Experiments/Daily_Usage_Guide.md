# Daily Usage Guide: Mac M4 Meeting Transcriber

This is your daily operational guide for using the **MLX Whisper + Pyannote** offline transcription system.

### Prerequisites (Do once)
1. Ensure your laptop is plugged in or well-charged.
2. Have Ollama running in the background (`open -a Ollama`).
3. Ensure your laptop is positioned as centrally as possible. Since the laptop remains stationary during meetings, if the audio quality drops for distant speakers, consider pairing a cheap Bluetooth microphone and placing it closer to the center of the table.

### Daily Workflow

1. **Launch the Interface**
   Open your terminal, navigate to your workspace, and run the Python UI script (e.g., `python brain_ui.py` or whatever your main interface file is named). 

2. **Start the Meeting**
   - Click the **Record** button in the UI. 
   - You will see the live timer counting up.
   - Speak naturally. English is preferred, but the system handles Hindi terms well.

3. **End the Meeting**
   - Click **Stop Recording**.
   - The system will automatically begin:
     - Transcribing via Apple Neural Engine (~5s per minute of audio).
     - Diarizing via Pyannote.
     - Extracting minutes and updating the Knowledge Graph.

4. **Reviewing the Minutes**
   - Once processing completes, switch to the **Knowledge Graph** tab to query your meeting.
   - The raw transcript and generated minutes will be saved in the `transcripts/` and `minutes/` folders respectively.

### Troubleshooting
- **Recording Stuck:** Run `pkill -f "ffmpeg.*avfoundation"` in your terminal.
- **Hallucinations (Cyrillic or repetition):** The system's noise filters will drop repetitive hallucinations, but clean audio is best.
