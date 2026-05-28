# MEA AI Second Brain — Start Here

## To launch the UI, run this one command in Terminal:

```bash
cd ~/Downloads/"Claude Experiments"/Cola/"MEA Agentic"/"MEA-AI-Second-Brain-—-Offline-Meeting-Transcription-Demo" && source .venv/bin/activate && python3 mea_ui.py
```

Browser opens automatically at `http://localhost:7860`

**To stop:** press `Ctrl+C` in Terminal.

---

Or double-click **`Launch MEA Brain.command`** in this folder (no Terminal needed).

---

## What's in this folder

| Item | Purpose |
|------|---------|
| `Launch MEA Brain.command` | Double-click to start — no terminal needed |
| `FOR_PARTICIPANTS/` | Print and hand out to programme attendees |
| `transcripts/` | All recordings and transcripts saved here |
| `minutes/` | Generated meeting minutes saved here |
| `knowledge_graph.db` | SQLite — all meetings, searchable |
| `docs/` | Architecture notes and Raspberry Pi guide |
| `mea_ui.py` | The web UI (don't move this) |
| `mea_diarize.py` | Transcription engine (don't move) |
| `mea_knowledge.py` | Knowledge graph engine (don't move) |
| `mea_summarize.py` | Minutes generator (don't move) |

---

## Ollama models in use

| Model | What it does | RAM needed |
|-------|-------------|-----------|
| `qwen3:4b` | Default — minutes + knowledge graph | 8 GB |
| `qwen3:8b` | Higher quality minutes, slower | 16 GB |
| `gemma3:1b` | Fastest, lighter — good for entity extraction only | 4 GB |
| `llama3.2:1b` | Lightweight fallback | 4 GB |

Switch models in the UI dropdown — no config file change needed.

---

## If something breaks

1. Make sure Ollama is running: open a Terminal and run `ollama serve`
2. Make sure the venv is active: `source .venv/bin/activate`
3. Ffmpeg must be installed: `brew install ffmpeg`
4. HF token for speaker diarization: `export HF_TOKEN="hf_xxxx"` (add to `~/.zshrc` to persist)
