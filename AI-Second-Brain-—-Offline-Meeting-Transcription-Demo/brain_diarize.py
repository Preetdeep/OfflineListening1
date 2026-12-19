#!/usr/bin/env python3
"""
brain_diarize.py — Offline Transcription WITH Speaker Diarization
Uses WhisperX (faster-whisper + pyannote.audio) for "who said what" transcripts.
All processing is on-device. No internet after model download.

FIRST-TIME SETUP (one-time only — 3 model licences to accept):
  1. https://huggingface.co/pyannote/speaker-diarization-3.1  → accept licence
  2. https://huggingface.co/pyannote/segmentation-3.0         → accept licence
  3. https://huggingface.co/pyannote/speaker-diarization-community-1 → accept licence
     (pyannote 4.0 internally uses this for PLDA scoring)
  4. Create a token at https://huggingface.co/settings/tokens (read-only)
  5. Set it: export HF_TOKEN="hf_xxxxxxxxxxxx"
     Or pass: python3 brain_diarize.py meeting.wav --hf-token hf_xxxx

Usage:
    python3 brain_diarize.py meeting.wav                   # diarize + transcribe
    python3 brain_diarize.py meeting.wav --speakers 3      # hint: 3 speakers
    python3 brain_diarize.py meeting.wav --no-diarize      # just transcription (no HF token needed)
    python3 brain_diarize.py --mic 120                     # record 2 min then process

Models:
    Transcription: whisperx with small.en  (~490MB, accurate)
    Diarization:   pyannote/speaker-diarization-3.1  (~500MB, downloads once)
    Device:        mps (Apple Silicon) → cpu fallback
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE = Path(__file__).parent
AUDIO_DIR = WORKSPACE / "audio_in"
TRANSCRIPT_DIR = WORKSPACE / "transcripts"

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"

WHISPER_MODEL = "mlx-large-v3-turbo"  # default: MLX backend on Apple Neural Engine

# MLX model map — display name → HuggingFace repo
MLX_MODELS = {
    "mlx-large-v3-turbo": "mlx-community/whisper-large-v3-turbo",
    "mlx-large-v3":        "mlx-community/whisper-large-v3-mlx",
}

DEVICE = "cpu"         # WhisperX CTranslate2 does not use MPS — CPU only
COMPUTE_TYPE = "int8"  # int8 is optimal for CPU


# ── audio helpers ───────────────────────────────────────────────────────────

def ensure_wav(audio_path: Path) -> Path:
    if audio_path.suffix.lower() == ".wav":
        return audio_path
    wav_path = audio_path.with_suffix(".wav")
    print(f"  Converting to 16kHz mono WAV…")
    subprocess.run([
        FFMPEG, "-y", "-i", str(audio_path),
        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", str(wav_path)
    ], capture_output=True, check=True)
    return wav_path


def record_from_mic(duration_sec: int) -> Path:
    out_path = AUDIO_DIR / f"recording_{time.strftime('%Y%m%d_%H%M%S')}.wav"
    AUDIO_DIR.mkdir(exist_ok=True)
    print(f"  Recording {duration_sec}s from microphone…")
    subprocess.run([
        FFMPEG, "-y", "-f", "avfoundation", "-i", ":0",
        "-t", str(duration_sec),
        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", str(out_path)
    ], capture_output=True, check=True)
    print(f"  Saved: {out_path}")
    return out_path


# ── transcription + alignment ────────────────────────────────────────────────

def transcribe_and_align(audio_path: Path, device: str, compute_type: str,
                         model_name: str = WHISPER_MODEL) -> tuple:
    """Route to MLX (Apple Neural Engine) or WhisperX (CPU) based on model name."""
    if model_name in MLX_MODELS:
        return _transcribe_mlx(audio_path, MLX_MODELS[model_name])
    else:
        return _transcribe_whisperx(audio_path, device, compute_type, model_name)


def _clean_segments(segments: list) -> list:
    """
    Post-processing: remove hallucinated / non-English segments.
    Catches two failure modes:
      1. Cyrillic / non-Latin hallucinations (model guesses wrong language on silence)
      2. Repetition loops ("собствен собствен собствен…" or "I I I I I I")
    """
    import re
    cleaned = []
    for seg in segments:
        text = seg.get("text", "").strip()
        if not text:
            continue

        # ── Drop non-Latin segments ───────────────────────────────────────
        # Count non-ASCII (Cyrillic, Arabic, CJK, etc.) characters
        non_latin = sum(1 for c in text if ord(c) > 127 and not c.isspace())
        total     = max(1, len([c for c in text if not c.isspace()]))
        if non_latin / total > 0.25:          # >25% non-Latin → drop
            print(f"  [filter] non-Latin segment dropped: {text[:60]}")
            continue

        # ── Drop repetition loops ─────────────────────────────────────────
        words = text.lower().split()
        if len(words) >= 3:
            from collections import Counter

            # Check 1: single word dominates (>40% of all words)
            counts = Counter(words)
            if counts.most_common(1)[0][1] / len(words) > 0.40:
                print(f"  [filter] word-loop dropped: {text[:60]}")
                continue

            # Check 2: any 2-4 word PHRASE repeats 4+ times
            # catches "this is happening this is happening this is happening…"
            loop_found = False
            for phrase_len in range(2, 5):
                if len(words) < phrase_len * 4:
                    continue
                phrase_counts = Counter(
                    tuple(words[i:i+phrase_len])
                    for i in range(len(words) - phrase_len + 1)
                )
                if phrase_counts and phrase_counts.most_common(1)[0][1] >= 4:
                    loop_found = True
                    break
            if loop_found:
                print(f"  [filter] phrase-loop dropped: {text[:60]}")
                continue

        cleaned.append(seg)

    print(f"  Cleaned: {len(segments)} → {len(cleaned)} segments kept")
    return cleaned


def _transcribe_mlx(audio_path: Path, hf_repo: str) -> tuple:
    """Transcribe using MLX Whisper — runs on Apple Neural Engine, not CPU."""
    import mlx_whisper
    import whisperx

    wav = ensure_wav(audio_path)
    print(f"  Transcribing with MLX Whisper ({hf_repo}) on Apple Neural Engine…")
    t0 = time.time()

    result = mlx_whisper.transcribe(
        str(wav),
        path_or_hf_repo=hf_repo,
        language="en",
        word_timestamps=True,
        condition_on_previous_text=False,  # prevents repetition loops
        no_speech_threshold=0.80,          # raised: drop more inaudible segments
        compression_ratio_threshold=1.8,   # tighter: drop repetitive output faster
        # Anchor the model firmly in English — prevents Cyrillic hallucinations
        initial_prompt="This is a meeting transcript in English.",
        verbose=False,
    )
    print(f"  Transcribed in {time.time()-t0:.1f}s  ({len(result['segments'])} segments)")

    # Post-process: strip non-Latin and repetition-loop segments
    result["segments"] = _clean_segments(result["segments"])

    if not result["segments"]:
        print("  ⚠️  All segments filtered — audio may be too noisy or distant.")
        return {"segments": []}, whisperx.load_audio(str(wav))

    # Load audio array for WhisperX alignment + pyannote diarization
    audio = whisperx.load_audio(str(wav))

    # Word-level alignment — still use WhisperX for this step
    print(f"  Aligning words…")
    t0 = time.time()
    align_model, metadata = whisperx.load_align_model(language_code="en", device="cpu")
    result = whisperx.align(
        result["segments"], align_model, metadata, audio, "cpu",
        return_char_alignments=False
    )
    print(f"  Aligned in {time.time()-t0:.1f}s")
    return result, audio


def _transcribe_whisperx(audio_path: Path, device: str, compute_type: str,
                          model_name: str) -> tuple:
    """Transcribe using WhisperX/faster-whisper (CPU only)."""
    import whisperx

    print(f"  Loading WhisperX ({model_name}) on {device}…")
    t0 = time.time()
    asr_options = {
        "condition_on_previous_text": False,
        "no_speech_threshold": 0.65,
        "compression_ratio_threshold": 2.0,
    }
    model = whisperx.load_model(
        model_name, device, compute_type=compute_type,
        language="en", asr_options=asr_options,
    )
    print(f"  Loaded in {time.time()-t0:.1f}s")

    wav = ensure_wav(audio_path)
    audio = whisperx.load_audio(str(wav))

    print(f"  Transcribing: {audio_path.name}")
    t0 = time.time()
    result = model.transcribe(audio, batch_size=16, language="en")
    print(f"  Transcribed in {time.time()-t0:.1f}s  ({len(result['segments'])} segments)")

    print(f"  Aligning words…")
    t0 = time.time()
    align_model, metadata = whisperx.load_align_model(language_code="en", device=device)
    result = whisperx.align(
        result["segments"], align_model, metadata, audio, device,
        return_char_alignments=False
    )
    print(f"  Aligned in {time.time()-t0:.1f}s")
    return result, audio


# ── diarization ──────────────────────────────────────────────────────────────

def diarize(audio, result: dict, hf_token: str, device: str,
            min_speakers: int = None, max_speakers: int = None) -> list:
    import whisperx

    print(f"  Running speaker diarization (pyannote)…")
    t0 = time.time()

    diarize_kwargs = {"audio": audio}
    if min_speakers:
        diarize_kwargs["min_speakers"] = min_speakers
    if max_speakers:
        diarize_kwargs["max_speakers"] = max_speakers

    from whisperx.diarize import DiarizationPipeline
    # Explicitly use 3.1 — the default community-1 model requires separate gating
    diarize_model = DiarizationPipeline(
        model_name="pyannote/speaker-diarization-3.1",
        token=hf_token,
        device=device
    )
    diarize_segments = diarize_model(**diarize_kwargs)
    print(f"  Diarized in {time.time()-t0:.1f}s")

    from whisperx.diarize import assign_word_speakers
    result = assign_word_speakers(diarize_segments, result)
    return result["segments"]


# ── output formatting ────────────────────────────────────────────────────────

def format_transcript(segments: list, with_speakers: bool) -> str:
    lines = []
    current_speaker = None

    for seg in segments:
        speaker = seg.get("speaker", "SPEAKER_?") if with_speakers else None
        text = seg.get("text", "").strip()
        start = seg.get("start", 0)

        if not text:
            continue

        if with_speakers:
            if speaker != current_speaker:
                current_speaker = speaker
                label = f"**[{start:.1f}s] {speaker}**"
                lines.append(f"\n{label}")
            lines.append(f"  {text}")
        else:
            ts = f"[{start:.1f}s]"
            lines.append(f"**{ts}** {text}")

    return "\n".join(lines)


def save_transcript(segments: list, audio_path: Path, with_speakers: bool) -> tuple:
    TRANSCRIPT_DIR.mkdir(exist_ok=True)
    stem = audio_path.stem
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    suffix = "_diarized" if with_speakers else ""

    # Plain text — one line per speaker turn
    plain_lines = []
    current_speaker = None
    for seg in segments:
        speaker = seg.get("speaker", "") if with_speakers else ""
        text = seg.get("text", "").strip()
        if not text:
            continue
        if with_speakers and speaker != current_speaker:
            current_speaker = speaker
            plain_lines.append(f"\n{speaker}: {text}")
        else:
            plain_lines.append(text if not with_speakers else f"  {text}")
    txt_path = TRANSCRIPT_DIR / f"{stem}_{timestamp}{suffix}.txt"
    txt_path.write_text("\n".join(plain_lines))

    # Markdown with timestamps + speaker labels
    body = format_transcript(segments, with_speakers)
    md_lines = [
        "# Meeting Transcript",
        "",
        f"- **File**: {audio_path.name}",
        f"- **Date**: {timestamp}",
        f"- **Speaker diarization**: {'Yes' if with_speakers else 'No'}",
        "",
        "## Transcript",
        "",
        body,
        ""
    ]
    md_path = TRANSCRIPT_DIR / f"{stem}_{timestamp}{suffix}.md"
    md_path.write_text("\n".join(md_lines))

    print(f"  Transcript (plain): {txt_path}")
    print(f"  Transcript (markdown): {md_path}")
    return txt_path, md_path


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Offline meeting transcription with speaker diarization (WhisperX)"
    )
    parser.add_argument("audio", nargs="?", help="Audio file (.wav/.m4a/.mp3)")
    parser.add_argument("--mic", type=int, metavar="SEC", help="Record N seconds from mic first")
    parser.add_argument("--speakers", type=int, metavar="N", help="Expected number of speakers (improves accuracy)")
    parser.add_argument("--hf-token", default=os.environ.get("HF_TOKEN", ""),
                        help="HuggingFace token for pyannote (or set HF_TOKEN env var)")
    parser.add_argument("--no-diarize", action="store_true",
                        help="Skip speaker diarization (no HF token needed)")
    parser.add_argument("--model", default=WHISPER_MODEL, help="Whisper model size")
    parser.add_argument("--cpu", action="store_true", help="Force CPU (slower but no MPS needed)")
    args = parser.parse_args()

    device = "cpu" if args.cpu else DEVICE
    compute_type = "int8" if args.cpu else COMPUTE_TYPE

    # ── Get audio ──────────────────────────────────────────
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

    # ── Transcribe + align ─────────────────────────────────
    result, audio = transcribe_and_align(audio_path, device, compute_type, args.model)

    # ── Diarize ───────────────────────────────────────────
    with_speakers = not args.no_diarize
    if with_speakers:
        if not args.hf_token:
            print("""
  ⚠️  Speaker diarization requires a HuggingFace token.

  ONE-TIME SETUP:
  1. Sign up at https://huggingface.co
  2. Accept licence at https://huggingface.co/pyannote/speaker-diarization-3.1
  3. Accept licence at https://huggingface.co/pyannote/segmentation-3.0
  4. Create token at https://huggingface.co/settings/tokens
  5. export HF_TOKEN="hf_xxxx" in your shell (add to ~/.zshrc to persist)

  To run WITHOUT diarization (just transcription):
    python3 brain_diarize.py meeting.wav --no-diarize
""")
            sys.exit(1)

        segments = diarize(
            audio, result, args.hf_token, device,
            min_speakers=args.speakers, max_speakers=args.speakers
        )
    else:
        segments = result["segments"]

    # ── Save ──────────────────────────────────────────────
    txt_path, md_path = save_transcript(segments, audio_path, with_speakers)

    print(f"\n{'='*60}")
    print(f"TRANSCRIPT_PATH={txt_path}")
    print(f"MARKDOWN_PATH={md_path}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
