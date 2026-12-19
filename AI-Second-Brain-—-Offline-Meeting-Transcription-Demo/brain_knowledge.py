#!/usr/bin/env python3
"""
brain_knowledge.py — Offline Meeting Knowledge Graph
Stores people, commitments, topics, and decisions from every meeting.
Uses SQLite (zero dependencies, built into Python) + Ollama for extraction.

Based on the architecture described in:
  - Singapore MFA NanoClaw (Dr Vivian Balakrishnan)
  - Karpathy's personal knowledge management approach (entity-centric graph)

Usage:
    python3 brain_knowledge.py ingest transcript.txt --title "Singapore bilateral"
    python3 brain_knowledge.py query "What did Singapore commit to?"
    python3 brain_knowledge.py list
    python3 brain_knowledge.py show meeting_id
"""

import argparse
import json
import os
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

WORKSPACE = Path(__file__).parent
DB_PATH   = WORKSPACE / "knowledge_graph.db"
OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen3:4b"


# ── Database ─────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    date        TEXT,
    created_at  TEXT NOT NULL,
    transcript  TEXT,
    summary     TEXT
);

CREATE TABLE IF NOT EXISTS entities (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id  INTEGER REFERENCES meetings(id),
    type        TEXT NOT NULL,   -- PERSON | COMMITMENT | TOPIC | DECISION | DATE | ORG
    value       TEXT NOT NULL,
    speaker     TEXT,
    context     TEXT
);

CREATE INDEX IF NOT EXISTS idx_entity_type  ON entities(type);
CREATE INDEX IF NOT EXISTS idx_entity_value ON entities(value);
CREATE INDEX IF NOT EXISTS idx_meeting_id   ON entities(meeting_id);
"""

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


# ── Ollama ────────────────────────────────────────────────────────────────────

def ollama(model: str, prompt: str, system: str = "") -> str:
    payload = json.dumps({
        "model": model, "prompt": prompt, "system": system,
        "stream": False, "options": {"temperature": 0.1, "num_ctx": 4096}
    }).encode()
    req = urllib.request.Request(OLLAMA_URL, data=payload,
                                 headers={"Content-Type": "application/json"})
    try:
        resp = urllib.request.urlopen(req, timeout=300)
        return json.loads(resp.read())["response"].strip()
    except Exception as e:
        print(f"  Ollama error: {e}")
        return ""


# ── Entity extraction ─────────────────────────────────────────────────────────

EXTRACT_SYSTEM = """You are an analyst extracting structured data from meeting transcripts.
Return ONLY valid JSON. No markdown, no explanation."""

EXTRACT_PROMPT = """Extract all entities from this meeting transcript.

Return a JSON object with these keys:
{{
  "date": "YYYY-MM-DD or null",
  "summary": "2-3 sentence summary of the meeting",
  "people": ["Name (role/country)" ...],
  "topics": ["topic 1", "topic 2" ...],
  "decisions": ["decision 1" ...],
  "commitments": [
    {{"by": "person/side", "what": "commitment text", "deadline": "date or null"}},
    ...
  ],
  "follow_ups": ["follow-up item 1" ...]
}}

TRANSCRIPT:
{transcript}"""


def extract_entities(transcript: str, model: str) -> dict:
    prompt = EXTRACT_PROMPT.format(transcript=transcript[:10000])
    raw = ollama(model, prompt, EXTRACT_SYSTEM)

    # Strip markdown code fences if present
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Attempt to extract the JSON object manually
        start = raw.find("{")
        end   = raw.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(raw[start:end])
            except Exception:
                pass
    print(f"  ⚠️  Could not parse entity JSON. Raw:\n{raw[:300]}")
    return {}


# ── Ingest ────────────────────────────────────────────────────────────────────

def ingest(transcript_path: str, title: str, model: str):
    text = Path(transcript_path).read_text()
    print(f"  Extracting entities from: {transcript_path}")
    t0 = time.time()

    data = extract_entities(text, model)
    print(f"  Extracted in {time.time()-t0:.1f}s")

    if not data:
        print("  ❌ Entity extraction failed — transcript saved without graph links.")
        data = {}

    conn = get_db()
    cur  = conn.cursor()

    cur.execute("""
        INSERT INTO meetings (title, date, created_at, transcript, summary)
        VALUES (?, ?, ?, ?, ?)
    """, (
        title,
        data.get("date"),
        time.strftime("%Y-%m-%d %H:%M:%S"),
        text,
        data.get("summary", "")
    ))
    meeting_id = cur.lastrowid

    # People
    for p in data.get("people", []):
        cur.execute("INSERT INTO entities (meeting_id, type, value) VALUES (?,?,?)",
                    (meeting_id, "PERSON", p))

    # Topics
    for t in data.get("topics", []):
        cur.execute("INSERT INTO entities (meeting_id, type, value) VALUES (?,?,?)",
                    (meeting_id, "TOPIC", t))

    # Decisions
    for d in data.get("decisions", []):
        cur.execute("INSERT INTO entities (meeting_id, type, value) VALUES (?,?,?)",
                    (meeting_id, "DECISION", d))

    # Commitments
    for c in data.get("commitments", []):
        if isinstance(c, dict):
            val  = c.get("what", str(c))
            by   = c.get("by", "")
            dead = c.get("deadline", "")
            cur.execute("""
                INSERT INTO entities (meeting_id, type, value, speaker, context)
                VALUES (?,?,?,?,?)
            """, (meeting_id, "COMMITMENT", val, by, dead))
        else:
            cur.execute("INSERT INTO entities (meeting_id, type, value) VALUES (?,?,?)",
                        (meeting_id, "COMMITMENT", str(c)))

    # Follow-ups
    for f in data.get("follow_ups", []):
        cur.execute("INSERT INTO entities (meeting_id, type, value) VALUES (?,?,?)",
                    (meeting_id, "FOLLOW_UP", f))

    conn.commit()
    conn.close()

    print(f"""
  ✅ Ingested: "{title}" (meeting_id={meeting_id})
     People:      {len(data.get('people', []))}
     Topics:      {len(data.get('topics', []))}
     Decisions:   {len(data.get('decisions', []))}
     Commitments: {len(data.get('commitments', []))}
     Follow-ups:  {len(data.get('follow_ups', []))}

  Summary: {data.get('summary', '—')}
""")
    return meeting_id


# ── Query ─────────────────────────────────────────────────────────────────────

QUERY_SYSTEM = """You are an analyst with access to a meeting knowledge base.
Answer questions based ONLY on the context provided. Be precise and cite meeting titles."""

QUERY_PROMPT = """Using the following meeting records, answer this question:

QUESTION: {question}

MEETING RECORDS:
{context}

Answer concisely. Cite which meeting each fact comes from."""


def ingest_if_new(transcript_path: str, title: str, model: str) -> str:
    """Ingest only if this transcript hasn't been ingested before. Returns status string."""
    conn = get_db()
    text = Path(transcript_path).read_text()
    existing = conn.execute(
        "SELECT id, title FROM meetings WHERE transcript=?", (text,)
    ).fetchone()
    conn.close()
    if existing:
        return f"Already in graph: \"{existing['title']}\" (id={existing['id']})"
    meeting_id = ingest(transcript_path, title, model)
    return f"✅ Ingested as meeting id={meeting_id}"


def query(question: str, model: str):
    conn = get_db()

    # Fetch all meetings — include full transcript text for richer answers
    meetings = conn.execute(
        "SELECT id, title, date, summary, transcript FROM meetings ORDER BY created_at DESC LIMIT 20"
    ).fetchall()

    if not meetings:
        print("  No meetings in knowledge graph yet. Run: python3 brain_knowledge.py ingest ...")
        return

    context_parts = []
    for m in meetings:
        entities = conn.execute(
            "SELECT type, value, speaker, context FROM entities WHERE meeting_id=?",
            (m["id"],)
        ).fetchall()

        lines = [f"\n### Meeting: {m['title']} ({m['date'] or 'date unknown'})"]

        # Structured entities first (concise)
        if m["summary"]:
            lines.append(f"Summary: {m['summary']}")

        by_type: dict = {}
        for e in entities:
            by_type.setdefault(e["type"], []).append(e)

        for etype, items in by_type.items():
            lines.append(f"\n{etype}S:")
            for item in items:
                line = f"  - {item['value']}"
                if item["speaker"]:
                    line += f" (by: {item['speaker']})"
                if item["context"]:
                    line += f" [deadline: {item['context']}]"
                lines.append(line)

        # Full transcript as fallback context (truncated per meeting)
        if m["transcript"]:
            lines.append(f"\nFull transcript (excerpt):\n{m['transcript'][:2000]}")

        context_parts.append("\n".join(lines))

    conn.close()

    context = "\n\n---\n".join(context_parts)
    prompt  = QUERY_PROMPT.format(question=question, context=context[:12000])

    print(f"  Querying knowledge graph with {model}…")
    t0 = time.time()
    answer = ollama(model, prompt, QUERY_SYSTEM)
    print(f"  Answered in {time.time()-t0:.1f}s\n")
    print(answer)


# ── List meetings ─────────────────────────────────────────────────────────────

def list_meetings():
    conn = get_db()
    rows = conn.execute(
        "SELECT id, title, date, created_at FROM meetings ORDER BY created_at DESC"
    ).fetchall()
    conn.close()

    if not rows:
        print("  No meetings yet.")
        return

    print(f"\n{'ID':<4} {'Date':<12} {'Title':<50} {'Ingested'}")
    print("─" * 80)
    for r in rows:
        print(f"{r['id']:<4} {r['date'] or '—':<12} {r['title'][:48]:<50} {r['created_at'][:10]}")


# ── Show single meeting ───────────────────────────────────────────────────────

def show_meeting(meeting_id: int):
    conn = get_db()
    m = conn.execute("SELECT * FROM meetings WHERE id=?", (meeting_id,)).fetchone()
    if not m:
        print(f"  Meeting {meeting_id} not found.")
        return

    entities = conn.execute(
        "SELECT type, value, speaker, context FROM entities WHERE meeting_id=? ORDER BY type",
        (meeting_id,)
    ).fetchall()
    conn.close()

    print(f"\n# {m['title']}")
    print(f"Date: {m['date'] or '—'} · Ingested: {m['created_at']}\n")
    if m["summary"]:
        print(f"**Summary:** {m['summary']}\n")

    by_type: dict = {}
    for e in entities:
        by_type.setdefault(e["type"], []).append(e)

    for etype, items in sorted(by_type.items()):
        print(f"\n## {etype}S")
        for item in items:
            line = f"  - {item['value']}"
            if item["speaker"]:
                line += f"  ← {item['speaker']}"
            if item["context"]:
                line += f"  [by: {item['context']}]"
            print(line)


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Meeting Knowledge Graph")
    sub = parser.add_subparsers(dest="cmd")

    p_ingest = sub.add_parser("ingest", help="Ingest a transcript")
    p_ingest.add_argument("transcript", help="Path to transcript file")
    p_ingest.add_argument("--title", default="Untitled Meeting")
    p_ingest.add_argument("--model", default=DEFAULT_MODEL)

    p_query = sub.add_parser("query", help="Query the knowledge graph")
    p_query.add_argument("question")
    p_query.add_argument("--model", default=DEFAULT_MODEL)

    sub.add_parser("list", help="List all ingested meetings")

    p_show = sub.add_parser("show", help="Show a specific meeting")
    p_show.add_argument("meeting_id", type=int)

    args = parser.parse_args()

    if args.cmd == "ingest":
        ingest(args.transcript, args.title, args.model)
    elif args.cmd == "query":
        query(args.question, args.model)
    elif args.cmd == "list":
        list_meetings()
    elif args.cmd == "show":
        show_meeting(args.meeting_id)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
