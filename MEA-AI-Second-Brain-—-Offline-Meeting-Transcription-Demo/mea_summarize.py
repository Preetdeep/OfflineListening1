#!/usr/bin/env python3
"""
mea_summarize.py — Meeting Minutes Generator
Takes a transcript and produces structured diplomatic meeting minutes
using local Ollama (fully offline).

Usage:
    python3 mea_summarize.py transcript.txt
    python3 mea_summarize.py transcript.txt --model qwen3:8b
    python3 mea_summarize.py transcript.txt --format sop    # for internal SOP/action-items
"""

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

# ── config ──────────────────────────────────────────────
WORKSPACE = Path(__file__).parent
MINUTES_DIR = WORKSPACE / "minutes"
OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen3:4b"

# ── Ollama client ───────────────────────────────────────
def ollama_generate(model: str, prompt: str, system: str = "") -> str:
    """Call local Ollama API for text generation."""
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": 0.3, "num_ctx": 8192}
    }).encode("utf-8")

    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req)
    return json.loads(resp.read())["response"]


def check_ollama(model: str) -> bool:
    """Verify Ollama is running and model is available."""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags")
        resp = json.loads(urllib.request.urlopen(req).read())
        models = [m["name"] for m in resp.get("models", [])]
        if model not in models:
            print(f"  Model '{model}' not found. Available: {', '.join(models)}")
            return False
        return True
    except Exception as e:
        print(f"  Ollama not reachable: {e}")
        return False


# ── prompts ──────────────────────────────────────────────
SYSTEM_PROMPT = """You are a diplomatic note-taker for the Ministry of External Affairs, Government of India.
You produce precise, structured meeting minutes from transcripts.
Follow these rules:
1. Use formal diplomatic tone — neutral, precise, actionable.
2. Identify all participants mentioned by name or title.
3. Extract decisions, action items, and deadlines explicitly.
4. Flag any commitments made by Indian side or counterpart.
5. Note any follow-up required.
6. Keep sections crisp. No fluff.
7. If information is missing, mark it as [Not mentioned] — do not invent."""

MEETING_MINUTES_PROMPT = """Produce structured diplomatic meeting minutes from the following transcript.

Format exactly as follows:

# Meeting Minutes
**Date**: [date if mentioned, else "Not specified"]
**Participants**: [names and titles]
**Venue**: [if mentioned]
**Subject**: [main topic in one line]

## Key Discussion Points
- [bullet points, one per substantive topic]

## Decisions Taken
- [specific decisions, with who committed to what]

## Action Items
| # | Action | Owner | Deadline |
|---|--------|-------|----------|
| 1 | [specific action] | [name/dept] | [date or TBD] |

## Commitments by Indian Side
- [specific promises or offers made]

## Commitments by Counterpart
- [specific promises or offers made]

## Follow-up Required
- [next steps, meetings, documents to share]

## Risk / Sensitivity Flags
- [anything diplomatically sensitive, disagreements, or tension points]

---

TRANSCRIPT:
{transcript}"""

SOP_PROMPT = """You are an AI assistant for a senior MEA officer. Extract a crisp internal SOP/action memo from the following meeting transcript.

Focus only on:
1. What needs to happen next (action items, deadlines)
2. What was decided (one line each)
3. Who said what that matters (key positions stated)
4. Anything flagged for higher-ups (EAM, FS, PMO)

Keep it tight — a 1-page internal note. No diplomatic flourish.

TRANSCRIPT:
{transcript}"""


# ── generation ──────────────────────────────────────────
def generate_minutes(transcript: str, model: str, format_type: str = "minutes") -> str:
    """Generate meeting minutes from transcript."""
    if not check_ollama(model):
        sys.exit(1)

    print(f"  Generating {format_type} with {model}...")
    t0 = time.time()

    if format_type == "sop":
        prompt = SOP_PROMPT.format(transcript=transcript)
        system = "You are an internal policy advisor. Be direct and useful."
    else:
        prompt = MEETING_MINUTES_PROMPT.format(transcript=transcript)
        system = SYSTEM_PROMPT

    result = ollama_generate(model, prompt, system)
    print(f"  Generated in {time.time() - t0:.1f}s")
    return result


# ── output ──────────────────────────────────────────────
def save_minutes(content: str, source_name: str, format_type: str) -> Path:
    """Save minutes to markdown file."""
    MINUTES_DIR.mkdir(exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    stem = Path(source_name).stem
    filename = f"{stem}_{format_type}_{timestamp}.md"
    path = MINUTES_DIR / filename
    path.write_text(content)
    print(f"  Minutes saved: {path}")
    return path


# ── CLI ──────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Generate meeting minutes from transcript")
    parser.add_argument("transcript", help="Path to transcript file (.txt or .md)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model name")
    parser.add_argument("--format", default="minutes", choices=["minutes", "sop"],
                        help="Output format: minutes (diplomatic) or sop (internal brief)")
    args = parser.parse_args()

    transcript_path = Path(args.transcript)
    if not transcript_path.exists():
        print(f"Error: file not found: {transcript_path}")
        sys.exit(1)

    transcript = transcript_path.read_text()
    print(f"  Transcript: {len(transcript)} chars")

    # Truncate if needed (8K context window)
    if len(transcript) > 14000:
        print(f"  ⚠️  Transcript too long ({len(transcript)} chars), truncating...")
        transcript = transcript[:14000]

    minutes = generate_minutes(transcript, args.model, args.format)
    path = save_minutes(minutes, transcript_path.name, args.format)

    print(f"\n{'='*60}")
    print(minutes)
    print(f"\n{'='*60}")
    print(f"MINUTES_PATH={path}")


if __name__ == "__main__":
    main()
