#!/usr/bin/env python3
"""
brain_watch.py — Drop-zone Watcher
Monitors a folder for new audio files. When one appears, runs the full
pipeline automatically and sends results to WhatsApp via Cola.

Usage:
    python3 brain_watch.py                          # watch default folder
    python3 brain_watch.py --folder ~/Desktop/brain_meetings
    python3 brain_watch.py --once                   # process existing files, then exit

The watcher folder is ~/Desktop/brain_inbox/ by default.
Drop any audio file (m4a, mp3, wav, etc.) in there — it gets processed.
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(__file__).parent
DEFAULT_WATCH = Path.home() / "Desktop" / "brain_inbox"
PIPELINE_SCRIPT = WORKSPACE / "brain_pipeline.py"
PROCESSED_DIR = None

# File extensions we accept
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".aiff", ".wma", ".opus", ".caf"}


def process_file(audio_path: Path):
    """Run full pipeline on an audio file."""
    print(f"\n{'='*60}")
    print(f"  📁 New file detected: {audio_path.name}")
    print(f"  ⏰ {datetime.now().strftime('%H:%M:%S')}")
    print(f"{'='*60}")

    try:
        subprocess.run(
            [sys.executable, str(PIPELINE_SCRIPT), str(audio_path), "--sop"],
            timeout=600
        )

        # Move processed file
        processed = audio_path.parent / "processed"
        processed.mkdir(exist_ok=True)
        dest = processed / audio_path.name
        audio_path.rename(dest)
        print(f"  ✅ Processed → moved to {dest}")

    except subprocess.TimeoutExpired:
        print(f"  ❌ Timeout (10 min) processing {audio_path.name}")
    except Exception as e:
        print(f"  ❌ Error: {e}")


def scan_folder(folder: Path):
    """Process all audio files in folder."""
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() in AUDIO_EXTS and f.is_file():
            process_file(f)


def watch_folder(folder: Path):
    """Watch folder indefinitely for new files (polling)."""
    known = set()
    print(f"  👁️  Watching: {folder}")
    print(f"  Drop audio files here. Ctrl+C to stop.\n")

    while True:
        try:
            current_files = set(folder.iterdir())
            audio_files = {f for f in current_files if f.suffix.lower() in AUDIO_EXTS}

            new_files = audio_files - known
            for f in new_files:
                process_file(f)
                known.add(f)

            # Clean up known set (remove deleted files)
            known = {f for f in known if f.exists()}

            time.sleep(2)
        except KeyboardInterrupt:
            print("\n  👋 Stopped watching.")
            break


def main():
    parser = argparse.ArgumentParser(description="Watch folder for audio → auto-pipeline")
    parser.add_argument("--folder", default=str(DEFAULT_WATCH), help="Folder to watch")
    parser.add_argument("--once", action="store_true", help="Process existing files and exit")
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)

    if args.once:
        scan_folder(folder)
    else:
        watch_folder(folder)


if __name__ == "__main__":
    main()
