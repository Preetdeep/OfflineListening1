#!/usr/bin/env python3
"""
brain_chat.py — Chat With Your Transcript
Loads a transcript into Ollama's context and lets you ask questions.
Fully offline — the transcript never leaves your machine.

Usage:
    python3 brain_chat.py transcripts/test_meeting.txt
    python3 brain_chat.py transcripts/test_meeting.txt --model deepseek-r1:7b
    python3 brain_chat.py transcripts/test_meeting.txt --question "What deadlines were committed?"

Interactive mode: just run with a transcript, type questions.
One-shot mode: pass --question to get a single answer and exit.
"""

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen3:8b"
SYSTEM_CHAT = """You are an AI assistant helping a senior officer review meeting transcripts.
You have access to the full transcript below. Answer questions based ONLY on what's in the transcript.
If something is not in the transcript, say "Not mentioned in the transcript."
Be precise — quote relevant parts when useful. Keep answers crisp."""


def ollama_generate(model: str, prompt: str, system: str = "") -> str:
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": 0.3, "num_ctx": 16384}
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())["response"]


def build_context(transcript: str, question: str, history: list = None) -> str:
    """Build prompt with transcript + conversation history."""
    ctx = f"""TRANSCRIPT:
---
{transcript}
---

"""
    if history:
        for q, a in history[-6:]:  # last 6 Q&A pairs
            ctx += f"Q: {q}\nA: {a}\n\n"
    ctx += f"Q: {question}\nA:"
    return ctx


def one_shot(transcript: str, question: str, model: str):
    """Single question, answer, exit."""
    prompt = build_context(transcript, question)
    print(f"  Thinking ({model})...\n")
    answer = ollama_generate(model, prompt, SYSTEM_CHAT)
    print(answer)
    return answer


def interactive(transcript: str, model: str):
    """Interactive Q&A loop."""
    print(f"\n  📋 Transcript loaded. Ask questions. Type 'quit' to exit.\n")
    history = []

    while True:
        try:
            q = input("  ❓ > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  👋 Done.")
            break

        if q.lower() in ("quit", "exit", "q"):
            print("  👋 Done.")
            break
        if not q:
            continue

        prompt = build_context(transcript, q, history)
        print(f"  💭 Thinking...")
        a = ollama_generate(model, prompt, SYSTEM_CHAT)
        print(f"\n{a}\n")
        history.append((q, a))


def main():
    parser = argparse.ArgumentParser(description="Chat with your meeting transcript")
    parser.add_argument("transcript", help="Path to transcript file")
    parser.add_argument("--question", help="One-shot question (skip interactive mode)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model")
    args = parser.parse_args()

    tp = Path(args.transcript)
    if not tp.exists():
        print(f"Error: not found: {tp}")
        sys.exit(1)

    transcript = tp.read_text()

    # Truncate for context window
    max_chars = 10000
    if len(transcript) > max_chars:
        print(f"  ⚠️  Transcript {len(transcript)} chars, using first {max_chars}")
        transcript = transcript[:max_chars]

    if args.question:
        one_shot(transcript, args.question, args.model)
    else:
        interactive(transcript, args.model)


if __name__ == "__main__":
    main()
