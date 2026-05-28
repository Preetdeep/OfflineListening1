import os
import time
import subprocess

def run_experiment():
    print("--- Running WhisperKit (Swift Native via CLI) ---")
    
    # Path to the compiled WhisperKit CLI
    cli_path = "./WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli"
    if not os.path.exists(cli_path):
        print(f"Error: Could not find WhisperKit CLI at {cli_path}")
        print("Please ensure you've compiled it with 'swift build -c release'")
        return

    audio_file = "./sample-audio/sample_meeting.wav"
    
    # WhisperKit will automatically download its optimized CoreML models to ~/.cache/whisperkit
    # on the first run. We'll use the base model for speed.
    model_name = "openai_whisper-base" 

    start_time = time.time()
    
    print(f"Transcribing using {model_name} on Neural Engine (ANE)...")
    
    # Run the CLI
    cmd = [
        cli_path,
        "transcribe",
        "--audio-path", audio_file,
        "--model", "whisper-base"
    ]
    
    try:
        # Using subprocess to run the swift binary
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        # WhisperKit CLI prints the transcript to stdout, along with some logs.
        # We can extract just the text, or save the raw output.
        transcript = result.stdout
        
        # Write to file with date prefix
        from datetime import datetime
        date_prefix = datetime.now().strftime("%Y%m%d")
        output_filename = f"{date_prefix}TestTranscript.txt"
        
        with open(output_filename, "w", encoding="utf-8") as f:
            f.write(transcript)
            
        print(f"Transcription took: {time.time() - start_time:.2f}s")
        print(f"Done! Saved to {output_filename}")
        
    except subprocess.CalledProcessError as e:
        print("Error running WhisperKit CLI:")
        print(e.stderr)

if __name__ == "__main__":
    run_experiment()
