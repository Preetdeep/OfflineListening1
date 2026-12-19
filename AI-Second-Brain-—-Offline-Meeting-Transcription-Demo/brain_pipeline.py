#!/usr/bin/env python3
"""
brain_pipeline.py — Full Offline Meeting Pipeline
Record → Transcribe → Summarize → Save

Usage:
    python3 brain_pipeline.py meeting.wav                    # transcribe + minutes
    python3 brain_pipeline.py meeting.wav --sop              # transcribe + internal SOP
    python3 brain_pipeline.py --mic 120                      # record 2min, full pipeline
    python3 brain_pipeline.py meeting.wav --transcribe-only  # skip summarization
    python3 brain_pipeline.py meeting.wav --model qwen3:4b   # use smaller LLM
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE = Path(__file__).parent
SCRIPT_DIR = WORKSPACE


def run_step(name: str, cmd: list) -> str:
    """Run a subprocess step, stream output, return last line (path)."""
    print(f"\n{'─'*60}")
    print(f"  STEP: {name}")
    print(f"{'─'*60}")

    result = subprocess.run(
        [sys.executable] + cmd,
        capture_output=True, text=True, cwd=str(WORKSPACE), timeout=600
    )

    print(result.stdout)
    if result.stderr:
        # faster-whisper prints warnings to stderr, not errors
        for line in result.stderr.strip().split("\n"):
            if "error" in line.lower() or "Error" in line:
                print(f"  ⚠️  {line}")

    if result.returncode != 0:
        print(f"  ❌ {name} failed (exit {result.returncode})")
        sys.exit(1)

    # Extract path from output
    for line in result.stdout.strip().split("\n"):
        if "PATH=" in line:
            return line.split("=", 1)[1].strip()

    return ""


def main():
    parser = argparse.ArgumentParser(description="Full offline meeting pipeline")
    parser.add_argument("audio", nargs="?", help="Audio file to process")
    parser.add_argument("--mic", type=int, metavar="SEC", help="Record from microphone")
    parser.add_argument("--whisper-model", default="small.en", help="Whisper model size")
    parser.add_argument("--model", default="qwen3:4b", help="Ollama model for summarization")
    parser.add_argument("--sop", action="store_true", help="Generate internal SOP instead of diplomatic minutes")
    parser.add_argument("--transcribe-only", action="store_true", help="Skip summarization")
    parser.add_argument("--summarize-only", help="Transcript file to summarize (skip transcription)")
    args = parser.parse_args()

    t_start = time.time()

    # ── Step 1: Transcribe ──────────────────────────────
    if args.summarize_only:
        transcript_path = args.summarize_only
        print(f"  Using existing transcript: {transcript_path}")
    else:
        cmd = [str(SCRIPT_DIR / "brain_transcribe.py")]
        if args.mic:
            cmd += ["--mic", str(args.mic)]
        elif args.audio:
            cmd.append(args.audio)
        else:
            parser.print_help()
            sys.exit(1)
        cmd += ["--model", args.whisper_model]

        transcript_path = run_step("Transcribe", cmd)
        if not transcript_path:
            print("  ❌ Transcription failed — no output path")
            sys.exit(1)

    if args.transcribe_only:
        print(f"\n  ✅ Pipeline complete (transcribe only) in {time.time() - t_start:.0f}s")
        return

    # ── Step 2: Summarize ───────────────────────────────
    fmt = "sop" if args.sop else "minutes"
    cmd = [
        str(SCRIPT_DIR / "brain_summarize.py"),
        transcript_path,
        "--model", args.model,
        "--format", fmt
    ]

    minutes_path = run_step("Summarize", cmd)

    # ── Done ─────────────────────────────────────────────
    total = time.time() - t_start
    print(f"\n{'='*60}")
    print(f"  ✅ Pipeline complete in {total:.0f}s")
    print(f"  📝 Transcript: {transcript_path}")
    print(f"  📋 Minutes:    {minutes_path}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
