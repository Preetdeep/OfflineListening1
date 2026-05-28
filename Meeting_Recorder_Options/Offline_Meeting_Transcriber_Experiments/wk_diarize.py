#!/usr/bin/env python3
"""
wk_diarize.py — Offline transcription + speaker diarization
Run with the mlx-whisper-pyannote venv Python.

Transcription : mlx_whisper  (Apple Neural Engine)
Diarization   : pyannote/speaker-diarization-3.1  (local, post first download)

Usage:
    python3 wk_diarize.py audio.wav
    python3 wk_diarize.py audio.wav --speakers 3
    python3 wk_diarize.py audio.wav --no-diarize
    python3 wk_diarize.py audio.wav --model mlx-large-v3

Prints TRANSCRIPT_PATH=... and MARKDOWN_PATH=... to stdout on success.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE      = Path(__file__).parent
TRANSCRIPT_DIR = WORKSPACE / "transcripts"
AUDIO_DIR      = WORKSPACE / "audio_in"
FFMPEG         = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"

MLX_MODELS = {
    "mlx-large-v3-turbo": "mlx-community/whisper-large-v3-turbo",
    "mlx-large-v3":        "mlx-community/whisper-large-v3-mlx",
    "mlx-small":           "mlx-community/whisper-small-mlx",
    "mlx-base":            "mlx-community/whisper-base-mlx",
}

TRANSCRIPT_DIR.mkdir(exist_ok=True)
AUDIO_DIR.mkdir(exist_ok=True)


def ensure_16k_wav(audio_path: Path) -> Path:
    wav_path = AUDIO_DIR / f"{audio_path.stem}_16k.wav"
    print(f"  Converting to 16kHz mono WAV…")
    subprocess.run([
        FFMPEG, "-y", "-i", str(audio_path),
        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", str(wav_path)
    ], capture_output=True, check=True)
    return wav_path


def transcribe_mlx(wav_path: Path, hf_repo: str) -> list:
    import mlx_whisper
    print(f"  Transcribing with MLX Whisper on Apple Neural Engine…")
    t0 = time.time()
    result = mlx_whisper.transcribe(
        str(wav_path),
        path_or_hf_repo=hf_repo,
        language="en",
        word_timestamps=True,
        condition_on_previous_text=False,
        no_speech_threshold=0.80,
        compression_ratio_threshold=1.8,
        initial_prompt="This is a meeting transcript in English.",
        verbose=False,
    )
    segments = result.get("segments", [])
    print(f"  Transcribed in {time.time()-t0:.1f}s — {len(segments)} segments")
    return segments


def diarize_pyannote(wav_path: Path, hf_token: str, num_speakers: int = None) -> list:
    """Returns list of (start, end, speaker_label)."""
    from pyannote.audio import Pipeline
    print(f"  Loading pyannote speaker diarization pipeline…")
    t0 = time.time()
    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-3.1",
        use_auth_token=hf_token
    )
    kwargs = {}
    if num_speakers:
        kwargs["num_speakers"] = num_speakers
    diarization = pipeline(str(wav_path), **kwargs)
    turns = [
        (turn.start, turn.end, speaker)
        for turn, _, speaker in diarization.itertracks(yield_label=True)
    ]
    print(f"  Diarized in {time.time()-t0:.1f}s — {len(set(t[2] for t in turns))} speakers found")
    return turns


def assign_speakers(segments: list, diarization: list) -> list:
    """Assign speaker label to each segment by maximum time overlap."""
    labeled = []
    for seg in segments:
        text = seg.get("text", "").strip()
        if not text:
            continue
        s_start = seg.get("start", 0)
        s_end   = seg.get("end", s_start + 0.1)

        best_speaker, best_overlap = "SPEAKER_?", 0.0
        for d_start, d_end, speaker in diarization:
            overlap = min(s_end, d_end) - max(s_start, d_start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = speaker

        labeled.append({
            "start":   s_start,
            "end":     s_end,
            "text":    text,
            "speaker": best_speaker,
        })
    return labeled


def format_and_save(segments: list, audio_path: Path, with_speakers: bool):
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    suffix = "_diarized" if with_speakers else ""

    # ── plain text ──────────────────────────────────────────
    plain, current = [], None
    for seg in segments:
        text    = seg.get("text", "").strip()
        speaker = seg.get("speaker", "") if with_speakers else ""
        if not text:
            continue
        if with_speakers and speaker != current:
            current = speaker
            plain.append(f"\n{speaker}:")
        plain.append(f"  {text}")
    txt_path = TRANSCRIPT_DIR / f"{audio_path.stem}_{timestamp}{suffix}.txt"
    txt_path.write_text("\n".join(plain), encoding="utf-8")

    # ── markdown ────────────────────────────────────────────
    body, current = [], None
    for seg in segments:
        text    = seg.get("text", "").strip()
        speaker = seg.get("speaker", "SPEAKER") if with_speakers else None
        start   = seg.get("start", 0)
        if not text:
            continue
        if with_speakers:
            if speaker != current:
                current = speaker
                body.append(f"\n**[{start:.1f}s] {speaker}**")
            body.append(f"  {text}")
        else:
            body.append(f"**[{start:.1f}s]** {text}")

    md_content = "\n".join([
        "# Meeting Transcript",
        f"- **File**: {audio_path.name}",
        f"- **Date**: {timestamp}",
        f"- **Speaker diarization**: {'Yes' if with_speakers else 'No'}",
        "",
        "## Transcript",
        "",
        *body,
        "",
    ])
    md_path = TRANSCRIPT_DIR / f"{audio_path.stem}_{timestamp}{suffix}.md"
    md_path.write_text(md_content, encoding="utf-8")

    print(f"  Saved: {txt_path.name}")
    return txt_path, md_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", help="Path to audio file")
    parser.add_argument("--model", default="mlx-large-v3-turbo",
                        choices=list(MLX_MODELS.keys()))
    parser.add_argument("--speakers", type=int, default=None,
                        help="Number of speakers (improves accuracy)")
    parser.add_argument("--hf-token", default=os.environ.get("HF_TOKEN", ""))
    parser.add_argument("--no-diarize", action="store_true")
    args = parser.parse_args()

    audio_path = Path(args.audio)
    if not audio_path.exists():
        print(f"ERROR: file not found: {audio_path}")
        sys.exit(1)

    wav_path = ensure_16k_wav(audio_path)
    hf_repo  = MLX_MODELS[args.model]
    segments = transcribe_mlx(wav_path, hf_repo)

    with_speakers = not args.no_diarize
    if with_speakers:
        if not args.hf_token:
            print("  WARNING: No HF_TOKEN — skipping diarization.")
            with_speakers = False
        else:
            diarization = diarize_pyannote(wav_path, args.hf_token, args.speakers)
            segments    = assign_speakers(segments, diarization)

    txt_path, md_path = format_and_save(segments, audio_path, with_speakers)

    print(f"\n{'='*60}")
    print(f"TRANSCRIPT_PATH={txt_path}")
    print(f"MARKDOWN_PATH={md_path}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
