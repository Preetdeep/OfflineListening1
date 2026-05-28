import gradio as gr
import subprocess
import os
import time
from datetime import datetime

WHISPERKIT_CLI = "./WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def transcribe_audio(audio_path):
    if not audio_path:
        return "No audio provided. Record or upload a file first.", ""

    if not os.path.exists(WHISPERKIT_CLI):
        return f"Error: WhisperKit CLI not found at {WHISPERKIT_CLI}", ""

    start_time = time.time()
    cmd = [WHISPERKIT_CLI, "transcribe", "--audio-path", audio_path, "--model", "whisper-base"]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=300)
        transcript = result.stdout.strip()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(SCRIPT_DIR, f"{timestamp}_MeetingTranscript.txt")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(transcript)

        elapsed = time.time() - start_time
        status = f"Done in {elapsed:.1f}s — saved to `{os.path.basename(output_path)}`"
        return transcript, status

    except subprocess.TimeoutExpired:
        return "Error: timed out after 5 minutes.", ""
    except subprocess.CalledProcessError as e:
        return f"WhisperKit error:\n{e.stderr}", "Failed."


with gr.Blocks(title="WhisperKit Transcriber") as app:
    gr.Markdown("## WhisperKit Offline Transcriber\nFully offline · Apple Neural Engine · M4")

    with gr.Row():
        with gr.Column():
            audio_input = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Record or Upload")
            btn = gr.Button("Transcribe", variant="primary")
            status = gr.Markdown("Ready.")
        with gr.Column():
            output = gr.Textbox(label="Transcript", lines=20)

    btn.click(fn=transcribe_audio, inputs=[audio_input], outputs=[output, status])


if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", server_port=7861, inbrowser=True)
