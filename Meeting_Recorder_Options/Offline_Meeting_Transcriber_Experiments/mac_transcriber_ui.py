import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import scrolledtext
import subprocess
import os
import time
from datetime import datetime
import threading

# Path to the compiled WhisperKit CLI
WHISPERKIT_CLI = "./WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli"

def run_transcription():
    # Ask user for an audio file
    file_path = filedialog.askopenfilename(
        title="Select Meeting Audio",
        filetypes=(("Audio Files", "*.wav *.mp3 *.m4a *.aac *.flac"), ("All Files", "*.*"))
    )
    
    if not file_path:
        return
        
    status_label.config(text="Status: Transcribing via Apple Neural Engine... (Please wait)")
    transcribe_btn.config(state="disabled")
    text_area.delete(1.0, tk.END)
    
    # Run in a separate thread to keep UI responsive
    def process():
        start_time = time.time()
        cmd = [
            WHISPERKIT_CLI,
            "transcribe",
            "--audio-path", file_path,
            "--model", "whisper-base"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            transcript = result.stdout
            
            # Save file with timestamp prefix
            date_prefix = datetime.now().strftime("%Y%m%d")
            output_filename = f"{date_prefix}_MeetingTranscript.txt"
            
            with open(output_filename, "w", encoding="utf-8") as f:
                f.write(transcript)
                
            elapsed = time.time() - start_time
            
            # Update UI from thread
            app.after(0, lambda: on_success(transcript, elapsed, output_filename))
            
        except subprocess.CalledProcessError as e:
            app.after(0, lambda: on_error(e.stderr))
            
    threading.Thread(target=process, daemon=True).start()

def on_success(transcript, elapsed, output_filename):
    status_label.config(text=f"Status: Done! Transcribed in {elapsed:.2f} seconds.")
    text_area.insert(tk.END, transcript)
    messagebox.showinfo("Success", f"Transcription saved locally to:\n{output_filename}")
    transcribe_btn.config(state="normal")

def on_error(error_text):
    status_label.config(text="Status: Error occurred during transcription.")
    text_area.insert(tk.END, f"ERROR:\n{error_text}")
    messagebox.showerror("Error", "Transcription failed. See text area for details.")
    transcribe_btn.config(state="normal")

# Setup Tkinter App
app = tk.Tk()
app.title("WhisperKit Native Transcriber (Mac M4)")
app.geometry("700x500")
app.configure(padx=20, pady=20)

title_label = tk.Label(app, text="🎙️ WhisperKit Offline Transcriber", font=("Helvetica", 18, "bold"))
title_label.pack(pady=(0, 10))

subtitle_label = tk.Label(app, text="Fully offline, lightning-fast transcription powered by the Apple Neural Engine.")
subtitle_label.pack(pady=(0, 20))

transcribe_btn = tk.Button(app, text="Select Audio File & Transcribe", command=run_transcription, font=("Helvetica", 14), height=2, width=30)
transcribe_btn.pack(pady=10)

status_label = tk.Label(app, text="Status: Ready", font=("Helvetica", 12), fg="blue")
status_label.pack(pady=10)

text_area = scrolledtext.ScrolledText(app, wrap=tk.WORD, width=80, height=15, font=("Helvetica", 12))
text_area.pack(pady=10, fill=tk.BOTH, expand=True)

app.mainloop()
