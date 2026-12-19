#!/usr/bin/env python3
"""
whisperkit_ui.py — WhisperKit AI Meeting Brain
4 tabs: Record · Upload · Minutes · Knowledge Graph
100% offline · Apple Neural Engine · No internet required.
"""

import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import gradio as gr
import brain_knowledge
import brain_summarize

WORKSPACE      = Path(__file__).parent
TRANSCRIPT_DIR = WORKSPACE / "transcripts"
MINUTES_DIR    = WORKSPACE / "minutes"
AUDIO_DIR      = WORKSPACE / "audio_in"
FFMPEG         = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"

# Python inside the mlx venv — has mlx_whisper + pyannote
MLX_PYTHON = str(WORKSPACE / "mlx-whisper-pyannote/.venv/bin/python3")
WK_DIARIZE = str(WORKSPACE / "wk_diarize.py")

# WhisperKit CLI (fast, no diarization)
WHISPERKIT_CLI = str(WORKSPACE / "WhisperKit/.build/arm64-apple-macosx/debug/whisperkit-cli")

for d in (TRANSCRIPT_DIR, MINUTES_DIR, AUDIO_DIR):
    d.mkdir(exist_ok=True)

# HF token for pyannote diarization
def _load_hf_token() -> str:
    token = os.environ.get("HF_TOKEN", "")
    if token:
        return token
    for rc in (Path.home() / ".zshrc", Path.home() / ".bashrc", Path.home() / ".profile"):
        if rc.exists():
            for line in rc.read_text().splitlines():
                line = line.strip()
                if line.startswith("export HF_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if token:
                        os.environ["HF_TOKEN"] = token
                        return token
    return ""

HF_TOKEN = _load_hf_token()

_rec_proc: subprocess.Popen | None = None
_rec_lock = threading.Lock()

OLLAMA_MODELS  = ["qwen3:4b", "qwen3:8b", "gemma3:1b", "llama3.2:1b", "deepseek-r1:7b"]
# whisper-base = WhisperKit Swift CLI (fast, no diarization)
# mlx-* = MLX Whisper on Neural Engine (supports diarization)
WHISPER_MODELS = ["whisper-base (WhisperKit)", "mlx-large-v3-turbo", "mlx-large-v3", "mlx-small"]

# Subprocess environment with Homebrew in PATH so ffmpeg is always found
_SUBPROCESS_ENV = os.environ.copy()
_SUBPROCESS_ENV["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{_SUBPROCESS_ENV.get('PATH', '')}"


# ── transcription helpers ─────────────────────────────────────────────────────

def _extract_path(output: str, key: str) -> str:
    for line in output.splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return ""


def _run_diarize(audio_path: Path, whisper_model: str,
                 do_diarize: bool, num_speakers: int) -> tuple[str, str]:
    """
    Call wk_diarize.py (mlx venv) and return (transcript_text, transcript_path).
    With diarization: mlx_whisper + pyannote.
    Without: mlx_whisper only (still Neural Engine, with timestamps).
    """
    cmd = [MLX_PYTHON, WK_DIARIZE, str(audio_path), "--model", whisper_model]
    if do_diarize and HF_TOKEN:
        cmd += ["--speakers", str(num_speakers), "--hf-token", HF_TOKEN]
    else:
        cmd.append("--no-diarize")

    result = subprocess.run(cmd, capture_output=True, text=True,
                            timeout=600, cwd=str(WORKSPACE), env=_SUBPROCESS_ENV)
    stdout = result.stdout
    transcript_path = _extract_path(stdout, "TRANSCRIPT_PATH")
    md_path         = _extract_path(stdout, "MARKDOWN_PATH")

    if not transcript_path or not Path(transcript_path).exists():
        raise RuntimeError(result.stderr[-800:] or "wk_diarize.py produced no output")

    text = Path(md_path).read_text() if md_path and Path(md_path).exists() \
           else Path(transcript_path).read_text()
    return text, transcript_path


def _run_whisperkit(audio_path: Path) -> tuple[str, str]:
    """WhisperKit CLI — fastest, no timestamps, no diarization."""
    wav_path = AUDIO_DIR / f"{audio_path.stem}_16k.wav"
    subprocess.run([
        FFMPEG, "-y", "-i", str(audio_path),
        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", str(wav_path)
    ], capture_output=True, check=True, env=_SUBPROCESS_ENV)

    result = subprocess.run(
        [WHISPERKIT_CLI, "transcribe", "--audio-path", str(wav_path), "--model", "whisper-base"],
        capture_output=True, text=True, timeout=300
    )
    transcript = result.stdout.strip() or result.stderr.strip()

    timestamp  = time.strftime("%Y%m%d_%H%M%S")
    txt_path   = TRANSCRIPT_DIR / f"{audio_path.stem}_{timestamp}.txt"
    txt_path.write_text(transcript)
    return transcript, str(txt_path)


def _transcribe(audio_path: Path, whisper_model: str,
                do_diarize: bool, num_speakers: int) -> tuple[str, str]:
    if whisper_model.startswith("mlx-"):
        return _run_diarize(audio_path, whisper_model, do_diarize, num_speakers)
    else:
        # WhisperKit — fast, no diarization
        return _run_whisperkit(audio_path)


# ── Tab 1: Record ─────────────────────────────────────────────────────────────

def start_recording(whisper_model, do_diarize, num_speakers):
    global _rec_proc

    out_path = AUDIO_DIR / f"rec_{time.strftime('%Y%m%d_%H%M%S')}.wav"

    with _rec_lock:
        if _rec_proc is not None:
            yield "Already recording.", gr.update(), gr.update(interactive=False), gr.update(), ""
            return

        _rec_proc = subprocess.Popen([
            FFMPEG, "-y",
            "-f", "avfoundation", "-i", ":default",
            "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
            str(out_path)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    start = time.time()
    while _rec_proc is not None and _rec_proc.poll() is None:
        elapsed    = int(time.time() - start)
        mins, secs = divmod(elapsed, 60)
        yield (
            f"🔴 Recording… {mins:02d}:{secs:02d}  —  click Stop when done",
            gr.update(interactive=False),
            gr.update(interactive=True),
            gr.update(),
            ""
        )
        time.sleep(1)

    with _rec_lock:
        _rec_proc = None

    if not out_path.exists() or out_path.stat().st_size < 1000:
        yield "No audio captured.", gr.update(interactive=True), gr.update(interactive=False), gr.update(), ""
        return

    diarize_label = "with speaker diarization" if do_diarize else "without diarization"
    yield f"Recording saved. Transcribing {diarize_label}…", \
          gr.update(interactive=True), gr.update(interactive=False), gr.update(), ""

    try:
        text, txt_path = _transcribe(out_path, whisper_model, do_diarize, int(num_speakers))
    except Exception as e:
        yield f"Transcription error: {e}", gr.update(interactive=True), gr.update(interactive=False), gr.update(), ""
        return

    threading.Thread(
        target=brain_knowledge.ingest_if_new,
        args=(txt_path, out_path.stem.replace("_", " "), "qwen3:4b"),
        daemon=True
    ).start()

    yield (
        "Done · Transcript saved · Adding to knowledge graph…",
        gr.update(interactive=True),
        gr.update(interactive=False),
        gr.update(value=text),
        txt_path
    )


def stop_recording():
    global _rec_proc
    with _rec_lock:
        if _rec_proc and _rec_proc.poll() is None:
            _rec_proc.terminate()
            _rec_proc = None
            return "Recording stopped."
    return "No active recording."


# ── Tab 2: Upload ─────────────────────────────────────────────────────────────

def transcribe_upload(audio_file, whisper_model, do_diarize, num_speakers):
    if audio_file is None:
        yield "Upload a file first.", gr.update(), ""
        return

    diarize_label = "with speaker diarization" if do_diarize else "without diarization"
    yield f"Transcribing {diarize_label} ({whisper_model})…", gr.update(), ""

    try:
        text, txt_path = _transcribe(
            Path(audio_file), whisper_model, do_diarize, int(num_speakers)
        )
    except Exception as e:
        yield f"Error: {e}", gr.update(), ""
        return

    threading.Thread(
        target=brain_knowledge.ingest_if_new,
        args=(txt_path, Path(audio_file).stem.replace("_", " "), "qwen3:4b"),
        daemon=True
    ).start()

    yield "Done · Added to knowledge graph", gr.update(value=text), txt_path


# ── Tab 3: Minutes ────────────────────────────────────────────────────────────

def generate_minutes(transcript_path: str, fmt: str, model: str):
    if not transcript_path or not Path(transcript_path).exists():
        yield "No transcript yet — record or upload first."
        return
    if not brain_summarize.check_ollama(model):
        yield f"Ollama model '{model}' not found. Run: `ollama pull {model}`"
        return

    yield f"Generating {fmt} with {model}…"
    fmt_flag   = "sop" if "SOP" in fmt else "minutes"
    transcript = Path(transcript_path).read_text()
    if len(transcript) > 14000:
        transcript = transcript[:14000]
    try:
        result = brain_summarize.generate_minutes(transcript, model, fmt_flag)
        brain_summarize.save_minutes(result, Path(transcript_path).name, fmt_flag)
        yield result
    except Exception as e:
        yield f"Error: {e}"


# ── Tab 4: Knowledge Graph ────────────────────────────────────────────────────

def kg_ingest(transcript_path: str, title: str, model: str):
    if not transcript_path or not Path(transcript_path).exists():
        yield "No transcript yet."
        return
    yield f"Extracting entities with {model}…"
    try:
        yield brain_knowledge.ingest_if_new(transcript_path, title or "Untitled Meeting", model)
    except Exception as e:
        yield f"Error: {e}"


def kg_query(question: str, model: str):
    if not question.strip():
        yield "Enter a question."
        return
    yield f"Searching with {model}…"
    try:
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            brain_knowledge.query(question, model)
        yield buf.getvalue().strip() or "No answer returned."
    except Exception as e:
        yield f"Error: {e}"


def kg_list():
    try:
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            brain_knowledge.list_meetings()
        return buf.getvalue().strip() or "No meetings yet."
    except Exception as e:
        return f"Error: {e}"


# ── UI ────────────────────────────────────────────────────────────────────────

def build_ui():
    hf_status = "HF_TOKEN loaded · Speaker diarization available" if HF_TOKEN \
                else "⚠️  No HF_TOKEN — speaker diarization disabled (add to ~/.zshrc)"

    with gr.Blocks(title="WhisperKit AI Meeting Brain") as app:

        gr.Markdown(
            "# WhisperKit AI Meeting Brain\n"
            "**Fully offline · Apple Neural Engine · Nothing leaves this machine**"
        )
        gr.Markdown(f"*{hf_status}*")

        transcript_state = gr.State("")

        with gr.Tabs():

            # ── Tab 1: Record ──────────────────────────────────────────
            with gr.Tab("🎙 Record Meeting"):
                gr.Markdown("### Record from MacBook microphone · Click Stop when done")

                with gr.Row():
                    rec_whisper_model = gr.Dropdown(
                        choices=WHISPER_MODELS, value="mlx-large-v3-turbo",
                        label="Whisper model",
                        info="mlx = Apple Neural Engine (accurate) · mlx-base = fastest"
                    )
                    rec_diarize = gr.Checkbox(
                        value=bool(HF_TOKEN),
                        label="Speaker diarization (who said what)",
                        interactive=bool(HF_TOKEN)
                    )
                    rec_speakers = gr.Number(
                        value=2, minimum=1, maximum=8, step=1,
                        label="Number of speakers"
                    )

                with gr.Row():
                    rec_btn  = gr.Button("⏺  Start Recording", variant="primary", scale=3)
                    stop_btn = gr.Button("⏹  Stop", variant="stop", scale=1, interactive=False)

                rec_status     = gr.Markdown("Ready.")
                rec_transcript = gr.Textbox(label="Transcript", lines=18, interactive=False)

                rec_btn.click(
                    start_recording,
                    inputs=[rec_whisper_model, rec_diarize, rec_speakers],
                    outputs=[rec_status, rec_btn, stop_btn, rec_transcript, transcript_state]
                )
                stop_btn.click(stop_recording, outputs=[rec_status])

            # ── Tab 2: Upload ──────────────────────────────────────────
            with gr.Tab("📁 Upload Audio File"):
                gr.Markdown("### Upload .wav · .m4a · .mp3")

                audio_upload = gr.Audio(sources=["upload"], type="filepath",
                                        label="Drop file here or click to browse")
                with gr.Row():
                    up_model    = gr.Dropdown(
                        choices=WHISPER_MODELS, value="mlx-large-v3-turbo",
                        label="Whisper model"
                    )
                    up_diarize  = gr.Checkbox(
                        value=bool(HF_TOKEN),
                        label="Speaker diarization",
                        interactive=bool(HF_TOKEN)
                    )
                    up_speakers = gr.Number(value=2, minimum=1, maximum=8, step=1,
                                            label="Number of speakers")

                up_btn        = gr.Button("Transcribe", variant="primary")
                up_status     = gr.Markdown("Ready.")
                up_transcript = gr.Textbox(label="Transcript", lines=18, interactive=False)

                up_btn.click(
                    transcribe_upload,
                    inputs=[audio_upload, up_model, up_diarize, up_speakers],
                    outputs=[up_status, up_transcript, transcript_state]
                )

            # ── Tab 3: Minutes ─────────────────────────────────────────
            with gr.Tab("📋 Generate Minutes"):
                gr.Markdown(
                    "### Transcript → formal minutes or internal SOP\n"
                    "*Transcribe first, then come here.*"
                )

                with gr.Row():
                    min_fmt   = gr.Radio(
                        ["Diplomatic Minutes", "SOP (internal brief)"],
                        value="Diplomatic Minutes", label="Format"
                    )
                    min_model = gr.Dropdown(OLLAMA_MODELS, value="qwen3:4b", label="Ollama model")

                min_btn = gr.Button("Generate", variant="primary")
                min_out = gr.Markdown(label="Output")

                min_btn.click(
                    generate_minutes,
                    inputs=[transcript_state, min_fmt, min_model],
                    outputs=[min_out]
                )

            # ── Tab 4: Knowledge Graph ─────────────────────────────────
            with gr.Tab("🧠 Knowledge Graph"):
                gr.Markdown("### All your meetings, connected · SQLite + Ollama (local)")

                with gr.Accordion("Ingest transcript into graph", open=True):
                    with gr.Row():
                        kg_title_box = gr.Textbox(
                            label="Meeting title",
                            placeholder="e.g. Singapore MFA bilateral – May 2026"
                        )
                        kg_model = gr.Dropdown(OLLAMA_MODELS, value="qwen3:4b", label="Ollama model")
                    kg_ingest_btn = gr.Button("Ingest", variant="primary")
                    kg_ingest_out = gr.Markdown()
                    kg_ingest_btn.click(
                        kg_ingest,
                        inputs=[transcript_state, kg_title_box, kg_model],
                        outputs=[kg_ingest_out]
                    )

                with gr.Accordion("Query across all meetings", open=True):
                    kg_q = gr.Textbox(
                        label="Ask a question",
                        placeholder="What did the Singapore side commit to?",
                        lines=2
                    )
                    kg_q_model = gr.Dropdown(OLLAMA_MODELS, value="qwen3:4b", label="Ollama model")
                    kg_q_btn   = gr.Button("Ask", variant="primary")
                    kg_q_out   = gr.Markdown()
                    kg_q_btn.click(
                        kg_query,
                        inputs=[kg_q, kg_q_model],
                        outputs=[kg_q_out]
                    )

                with gr.Accordion("All meetings in graph", open=False):
                    kg_list_btn = gr.Button("Refresh")
                    kg_list_out = gr.Markdown()
                    kg_list_btn.click(kg_list, outputs=[kg_list_out])

        gr.Markdown(
            "---\n"
            "*Runs 100% on this machine · No internet required · "
            "Transcripts → `transcripts/` · Minutes → `minutes/`*"
        )

    return app


if __name__ == "__main__":
    app = build_ui()
    app.launch(
        server_name="127.0.0.1",
        server_port=7861,
        inbrowser=True,
    )
