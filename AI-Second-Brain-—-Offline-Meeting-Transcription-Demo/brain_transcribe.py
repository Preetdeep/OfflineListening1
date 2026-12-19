#!/usr/bin/env python3
"""
brain_transcribe.py — Offline Audio Transcription
Uses faster-whisper (CTranslate2 backend) for fully offline, high-speed transcription.
All processing happens locally. No network calls after model download.

Usage:
    python3 brain_transcribe.py meeting.wav            # transcribe a file
    python3 brain_transcribe.py meeting.wav --model small  # use larger model
    python3 brain_transcribe.py --mic 30               # record 30s from mic

Models (auto-downloaded on first use):
    tiny.en   (~75MB) — fastest, good for clear English
    base.en   (~145MB) — balanced
    small.en  (~490MB) — accurate, recommended for meetings
    medium.en (~1.5GB) — very accurate, slower
    large-v3  (~3GB)  — best accuracy, needs good GPU
"""

import argparse
import os
import shutil
import sys
import subprocess
import time
from pathlib import Path

# ── config ──────────────────────────────────────────────
WORKSPACE = Path(__file__).parent
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
AUDIO_DIR = WORKSPACE / "audio_in"
TRANSCRIPT_DIR = WORKSPACE / "transcripts"
MODEL_SIZE = "small.en"  # default model
DEVICE = "cpu"
COMPUTE_TYPE = "int8"    # int8 for CPU, float16 for GPU

# ── transcription ───────────────────────────────────────
def ensure_wav(audio_path: Path) -> Path:
    """Convert any audio to 16kHz mono WAV for whisper."""
    wav_path = audio_path.with_suffix(".wav")
    if audio_path.suffix.lower() == ".wav":
        return audio_path
    print(f"  Converting to 16kHz mono WAV...")
    subprocess.run([
        FFMPEG, "-y", "-i", str(audio_path),
        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
        str(wav_path)
    ], capture_output=True)
    return wav_path


def transcribe(audio_path: Path, model_size: str = MODEL_SIZE) -> dict:
    """Transcribe audio file. Returns dict with segments and full text."""
    from faster_whisper import WhisperModel

    print(f"  Loading model '{model_size}'...")
    t0 = time.time()
    model = WhisperModel(model_size, device=DEVICE, compute_type=COMPUTE_TYPE)
    print(f"  Model loaded in {time.time() - t0:.1f}s")

    wav = ensure_wav(audio_path)
    print(f"  Transcribing: {audio_path.name}")

    segments, info = model.transcribe(str(wav), beam_size=5, language="en")
    print(f"  Detected language: {info.language} (prob={info.language_probability:.2f})")

    full_text = []
    segs = []
    for seg in segments:
        full_text.append(seg.text.strip())
        segs.append({
            "start": round(seg.start, 1),
            "end": round(seg.end, 1),
            "text": seg.text.strip()
        })
        ts = f"[{seg.start:6.1f}s -> {seg.end:6.1f}s]"
        print(f"  {ts} {seg.text.strip()}")

    elapsed = time.time() - t0
    print(f"  Done in {elapsed:.1f}s ({elapsed/len(full_text):.2f}s per segment)")

    return {
        "full_text": " ".join(full_text),
        "segments": segs,
        "language": info.language,
        "duration_s": info.duration,
        "model": model_size,
        "audio_file": str(audio_path),
    }


def record_from_mic(duration_sec: int) -> Path:
    """Record audio from default microphone."""
    out_path = AUDIO_DIR / f"recording_{time.strftime('%Y%m%d_%H%M%S')}.wav"
    print(f"  Recording {duration_sec}s from microphone...")
    subprocess.run([
        FFMPEG, "-y",
        "-f", "avfoundation", "-i", ":0",  # default mic on macOS
        "-t", str(duration_sec),
        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
        str(out_path)
    ], capture_output=True)
    print(f"  Saved: {out_path}")
    return out_path


# ── output ──────────────────────────────────────────────
def save_transcript(result: dict, audio_path: Path):
    """Save transcript to markdown + plain text."""
    stem = audio_path.stem
    timestamp = time.strftime("%Y%m%d_%H%M%S")

    # Plain text
    txt_path = TRANSCRIPT_DIR / f"{stem}_{timestamp}.txt"
    txt_path.write_text(result["full_text"])
    print(f"  Transcript saved: {txt_path}")

    # Markdown with timestamps
    md_path = TRANSCRIPT_DIR / f"{stem}_{timestamp}.md"
    md = [
        f"# Meeting Transcript",
        f"",
        f"- **File**: {Path(result['audio_file']).name}",
        f"- **Duration**: {result['duration_s']:.0f}s",
        f"- **Language**: {result['language']}",
        f"- **Model**: {result['model']}",
        f"- **Date**: {timestamp}",
        f"",
        f"## Full Transcript",
        f"",
    ]
    for seg in result["segments"]:
        ts = f"{seg['start']:.1f}s"
        md.append(f"**[{ts}]** {seg['text']}")
    md.append("")
    md_path.write_text("\n".join(md))
    print(f"  Markdown saved: {md_path}")

    return txt_path, md_path


# ── CLI ──────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Offline meeting transcription")
    parser.add_argument("audio", nargs="?", help="Audio file to transcribe")
    parser.add_argument("--model", default=MODEL_SIZE, help="Whisper model size")
    parser.add_argument("--mic", type=int, metavar="SEC", help="Record from microphone for N seconds")
    args = parser.parse_args()

    AUDIO_DIR.mkdir(exist_ok=True)
    TRANSCRIPT_DIR.mkdir(exist_ok=True)

    if args.mic:
        audio_path = record_from_mic(args.mic)
    elif args.audio:
        audio_path = Path(args.audio)
        if not audio_path.exists():
            print(f"Error: file not found: {audio_path}")
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)

    result = transcribe(audio_path, args.model)
    txt_path, md_path = save_transcript(result, audio_path)

    # Print summary for piping
    print(f"\n{'='*60}")
    print(f"TRANSCRIPT_PATH={txt_path}")
    print(f"MARKDOWN_PATH={md_path}")
    print(f"DURATION_SEC={result['duration_s']}")

    return result


if __name__ == "__main__":
    main()
