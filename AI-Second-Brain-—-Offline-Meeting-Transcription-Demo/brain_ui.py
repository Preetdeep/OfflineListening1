#!/usr/bin/env python3
"""
brain_ui.py — AI Second Brain · Local Web UI
Opens in browser at http://localhost:7860 · Runs 100% offline.

Usage:
    source .venv/bin/activate
    python3 brain_ui.py
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import gradio as gr
import brain_knowledge

WORKSPACE      = Path(__file__).parent
TRANSCRIPT_DIR = WORKSPACE / "transcripts"
MINUTES_DIR    = WORKSPACE / "minutes"
AUDIO_DIR      = WORKSPACE / "audio_in"
for d in (TRANSCRIPT_DIR, MINUTES_DIR, AUDIO_DIR):
    d.mkdir(exist_ok=True)

def _load_hf_token() -> str:
    """Get HF_TOKEN from env, or fall back to reading it from ~/.zshrc / ~/.bashrc."""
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
                        os.environ["HF_TOKEN"] = token   # propagate to subprocesses
                        return token
    return ""

HF_TOKEN   = _load_hf_token()
PYTHON     = sys.executable
OLLAMA_URL = "http://localhost:11434"
FFMPEG     = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"

# Global recording state
_rec_proc: subprocess.Popen | None = None
_rec_lock = threading.Lock()


# ── helpers ───────────────────────────────────────────────────────────────────

def _run(cmd: list, timeout: int = 600) -> tuple[str, str]:
    r = subprocess.run(cmd, capture_output=True, text=True,
                       timeout=timeout, cwd=str(WORKSPACE))
    return r.stdout, r.stderr


def _extract_path(output: str, key: str) -> str:
    for line in output.splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return ""


def _ollama_ok(model: str) -> bool:
    try:
        resp = json.loads(urllib.request.urlopen(
            f"{OLLAMA_URL}/api/tags", timeout=5).read())
        return any(m["name"] == model for m in resp.get("models", []))
    except Exception:
        return False


# ── recording ─────────────────────────────────────────────────────────────────

def start_recording(num_speakers: int, do_diarize: bool, whisper_model: str = "large-v3-turbo"):
    """
    Generator — records until Stop is clicked. No fixed duration.
    Yields (status_text, rec_btn, stop_btn, transcript, transcript_state).
    """
    global _rec_proc

    out_path = AUDIO_DIR / f"rec_{time.strftime('%Y%m%d_%H%M%S')}.wav"

    with _rec_lock:
        if _rec_proc is not None:
            yield "⚠️  Already recording.", gr.update(), gr.update(interactive=False), gr.update(), ""
            return

        # No -t flag → records until process is terminated by Stop button
        _rec_proc = subprocess.Popen([
            FFMPEG, "-y",
            "-f", "avfoundation", "-i", ":0",
            "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
            str(out_path)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Live elapsed timer — no countdown, just show how long we've been recording
    start = time.time()
    while _rec_proc is not None and _rec_proc.poll() is None:
        elapsed    = int(time.time() - start)
        mins, secs = divmod(elapsed, 60)
        yield (
            f"🔴 Recording… {mins:02d}:{secs:02d} · Click Stop when done",
            gr.update(value="⏹ Stop Recording", interactive=False),
            gr.update(value="⏹ Stop", interactive=True),
            gr.update(),
            ""
        )
        time.sleep(1)

    with _rec_lock:
        _rec_proc = None

    if not out_path.exists() or out_path.stat().st_size < 1000:
        yield "❌ No audio captured.", gr.update(value="⏺  Start Recording", interactive=True), gr.update(interactive=False), gr.update(), ""
        return

    yield "✅ Recording done. Transcribing…", gr.update(value="⏺  Start Recording", interactive=True), gr.update(interactive=False), gr.update(), ""

    # Transcribe
    cmd = [PYTHON, str(WORKSPACE / "brain_diarize.py"), str(out_path), "--model", whisper_model]
    if do_diarize:
        if not HF_TOKEN:
            yield (
                "⚠️  No HF_TOKEN set. Uncheck 'Speaker diarization' or set the token.",
                gr.update(value="⏺  Start Recording", interactive=True),
                gr.update(interactive=False),
                gr.update(), ""
            )
            return
        cmd += ["--speakers", str(num_speakers), "--hf-token", HF_TOKEN]
    else:
        cmd.append("--no-diarize")

    yield "🔄 Transcribing audio…", gr.update(interactive=True), gr.update(interactive=False), gr.update(), ""
    stdout, stderr = _run(cmd, timeout=600)

    transcript_path = _extract_path(stdout, "TRANSCRIPT_PATH")
    md_path         = _extract_path(stdout, "MARKDOWN_PATH")

    if not transcript_path or not Path(transcript_path).exists():
        yield (
            f"❌ Transcription failed.\n```\n{stderr[-600:]}\n```",
            gr.update(value="⏺  Start Recording", interactive=True),
            gr.update(interactive=False),
            gr.update(), ""
        )
        return

    text = Path(md_path).read_text() if md_path else Path(transcript_path).read_text()

    # Auto-ingest into knowledge graph (title = filename stem)
    title = Path(out_path).stem.replace("_", " ")
    threading.Thread(
        target=brain_knowledge.ingest_if_new,
        args=(transcript_path, title, "qwen3:4b"),
        daemon=True
    ).start()

    yield (
        "✅ Done · Added to knowledge graph",
        gr.update(value="⏺  Start Recording", interactive=True),
        gr.update(interactive=False),
        gr.update(value=text),
        transcript_path
    )


def stop_recording():
    global _rec_proc
    with _rec_lock:
        if _rec_proc and _rec_proc.poll() is None:
            _rec_proc.terminate()
            _rec_proc = None
            return "⏹ Recording stopped manually."
    return "No active recording."


# ── transcribe uploaded file ──────────────────────────────────────────────────

def transcribe_upload(audio_file, num_speakers: int, do_diarize: bool, whisper_model: str = "small.en"):
    if audio_file is None:
        yield "⚠️  Upload a file first.", gr.update(), ""
        return

    yield f"🔄 Transcribing with {whisper_model}…", gr.update(), ""

    cmd = [PYTHON, str(WORKSPACE / "brain_diarize.py"), str(audio_file), "--model", whisper_model]
    if do_diarize:
        if not HF_TOKEN:
            yield "⚠️  No HF_TOKEN. Uncheck speaker diarization.", gr.update(), ""
            return
        cmd += ["--speakers", str(num_speakers), "--hf-token", HF_TOKEN]
    else:
        cmd.append("--no-diarize")

    stdout, stderr = _run(cmd, timeout=600)
    transcript_path = _extract_path(stdout, "TRANSCRIPT_PATH")
    md_path         = _extract_path(stdout, "MARKDOWN_PATH")

    if not transcript_path or not Path(transcript_path).exists():
        yield f"❌ Failed.\n```\n{stderr[-600:]}\n```", gr.update(), ""
        return

    text = Path(md_path).read_text() if md_path else Path(transcript_path).read_text()

    # Auto-ingest into knowledge graph
    title = Path(audio_file).stem.replace("_", " ")
    threading.Thread(
        target=brain_knowledge.ingest_if_new,
        args=(transcript_path, title, "qwen3:4b"),
        daemon=True
    ).start()

    yield f"✅ Done · Added to knowledge graph", gr.update(value=text), transcript_path


# ── minutes ───────────────────────────────────────────────────────────────────

def generate_minutes(transcript_path: str, fmt: str, model: str):
    if not transcript_path or not Path(transcript_path).exists():
        yield "⚠️  No transcript yet. Record or upload first."
        return

    if not _ollama_ok(model):
        yield f"❌ Ollama model '{model}' not found. Run: `ollama pull {model}`"
        return

    yield f"🔄 Generating {fmt} with {model}…"

    fmt_flag = "sop" if "SOP" in fmt else "minutes"
    stdout, stderr = _run([
        PYTHON, str(WORKSPACE / "brain_summarize.py"),
        transcript_path, "--model", model, "--format", fmt_flag
    ], timeout=300)

    minutes_path = _extract_path(stdout, "MINUTES_PATH")
    if minutes_path and Path(minutes_path).exists():
        yield Path(minutes_path).read_text()
    else:
        yield f"❌ Failed.\n```\n{stderr[-600:]}\n```"


# ── knowledge graph ───────────────────────────────────────────────────────────

def kg_ingest(transcript_path: str, title: str, model: str):
    if not transcript_path or not Path(transcript_path).exists():
        yield "⚠️  No transcript yet."
        return
    yield f"🔄 Extracting entities with {model}…"
    stdout, stderr = _run([
        PYTHON, str(WORKSPACE / "brain_knowledge.py"), "ingest",
        transcript_path, "--title", title or "Untitled Meeting", "--model", model
    ], timeout=400)
    yield stdout.strip() or f"❌ {stderr[-400:]}"


def kg_query(question: str, model: str):
    if not question.strip():
        yield "⚠️  Enter a question."
        return
    yield f"🔄 Searching with {model}…"
    stdout, stderr = _run([
        PYTHON, str(WORKSPACE / "brain_knowledge.py"), "query",
        question, "--model", model
    ], timeout=120)
    yield stdout.strip() or f"❌ {stderr[-400:]}"


def kg_list():
    stdout, _ = _run([PYTHON, str(WORKSPACE / "brain_knowledge.py"), "list"])
    return stdout.strip() or "No meetings yet."


# ── UI ────────────────────────────────────────────────────────────────────────

def build_ui():
    models = ["qwen3:4b", "qwen3:8b", "gemma3:1b", "llama3.2:1b"]

    with gr.Blocks(title="AI Second Brain") as app:

        gr.Markdown("# AI Second Brain\n**Fully offline · Nothing leaves this machine**")

        transcript_state = gr.State("")

        with gr.Tabs():

            # ── Tab 1: Record ─────────────────────────────────────────
            with gr.Tab("🎙 Record Meeting"):
                gr.Markdown("### Record from MacBook microphone · Press Stop when the meeting ends")

                with gr.Row():
                    speakers_input = gr.Number(
                        value=2, minimum=1, maximum=8, step=1,
                        label="Number of speakers"
                    )
                    whisper_model_rec = gr.Dropdown(
                        choices=["mlx-large-v3-turbo", "mlx-large-v3", "large-v3-turbo", "small.en"],
                        value="mlx-large-v3-turbo",
                        label="Whisper model",
                        info="mlx = Apple Neural Engine (fast+accurate) · large-v3-turbo = CPU fallback · small.en = fastest"
                    )
                    diarize_check = gr.Checkbox(
                        value=True,
                        label="Identify who said what (speaker diarization)"
                    )

                with gr.Row():
                    rec_btn  = gr.Button("⏺  Start Recording", variant="primary", scale=3)
                    stop_btn = gr.Button("⏹  Stop", variant="stop", scale=1, interactive=False)

                rec_status   = gr.Markdown("Ready.")
                rec_transcript = gr.Markdown(label="Transcript")

                rec_btn.click(
                    start_recording,
                    inputs=[speakers_input, diarize_check, whisper_model_rec],
                    outputs=[rec_status, rec_btn, stop_btn, rec_transcript, transcript_state]
                )
                stop_btn.click(
                    stop_recording,
                    outputs=[rec_status]
                )

            # ── Tab 2: Upload ─────────────────────────────────────────
            with gr.Tab("📁 Upload Audio File"):
                gr.Markdown("### Upload .wav / .m4a / .mp3")

                audio_upload = gr.Audio(sources=["upload"], type="filepath",
                                        label="Drop file here or click to browse")
                with gr.Row():
                    up_speakers = gr.Number(value=2, minimum=1, maximum=8, step=1,
                                            label="Number of speakers")
                    up_diarize  = gr.Checkbox(value=True, label="Speaker diarization")
                    up_model    = gr.Dropdown(
                        choices=["mlx-large-v3-turbo", "mlx-large-v3", "large-v3-turbo", "small.en"],
                        value="mlx-large-v3-turbo",
                        label="Whisper model",
                        info="mlx = Apple Neural Engine · large-v3-turbo = CPU · small.en = fastest"
                    )

                up_btn        = gr.Button("Transcribe", variant="primary")
                up_status     = gr.Markdown("Ready.")
                up_transcript = gr.Markdown(label="Transcript")

                up_btn.click(
                    transcribe_upload,
                    inputs=[audio_upload, up_speakers, up_diarize, up_model],
                    outputs=[up_status, up_transcript, transcript_state]
                )

            # ── Tab 3: Minutes ────────────────────────────────────────
            with gr.Tab("📋 Generate Minutes"):
                gr.Markdown("### Transcript → formal minutes or SOP")
                gr.Markdown("*Transcribe first (Record or Upload tab), then come here.*")

                with gr.Row():
                    min_fmt   = gr.Radio(["Diplomatic Minutes", "SOP (internal brief)"],
                                         value="Diplomatic Minutes", label="Format")
                    min_model = gr.Dropdown(models, value="qwen3:4b", label="Model")

                min_btn = gr.Button("Generate", variant="primary")
                min_out = gr.Markdown(label="Output")

                min_btn.click(
                    generate_minutes,
                    inputs=[transcript_state, min_fmt, min_model],
                    outputs=[min_out]
                )

            # ── Tab 4: Knowledge Graph ────────────────────────────────
            with gr.Tab("🧠 Knowledge Graph"):
                gr.Markdown("### All your meetings, connected")

                with gr.Accordion("Ingest transcript into graph", open=True):
                    with gr.Row():
                        kg_title_box = gr.Textbox(
                            label="Meeting title",
                            placeholder="e.g. Singapore MFA bilateral – May 2026"
                        )
                        kg_model = gr.Dropdown(models, value="qwen3:4b", label="Model")
                    kg_ingest_btn = gr.Button("Ingest", variant="primary")
                    kg_ingest_out = gr.Markdown()
                    kg_ingest_btn.click(
                        kg_ingest,
                        inputs=[transcript_state, kg_title_box, kg_model],
                        outputs=[kg_ingest_out]
                    )

                with gr.Accordion("Query across all meetings", open=True):
                    kg_q       = gr.Textbox(
                        label="Ask a question",
                        placeholder="What did the Singapore side commit to?",
                        lines=2
                    )
                    kg_q_model = gr.Dropdown(models, value="qwen3:4b", label="Model")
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
            "Output saved to `transcripts/` and `minutes/`*"
        )

    return app


if __name__ == "__main__":
    app = build_ui()
    app.launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True,
        show_error=True,
        theme=gr.themes.Soft(),
    )
