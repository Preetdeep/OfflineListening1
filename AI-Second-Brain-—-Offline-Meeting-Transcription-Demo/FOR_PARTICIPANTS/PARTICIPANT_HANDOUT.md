# AI-Powered Meeting Transcription
## Tools for Government & Professional Contexts
### Programme Handout

---

## The Core Principle: Confidential = Offline. Public = Cloud.

> If you would not email the content to a third party, it should not touch a cloud server.

Diplomatic cables, internal policy drafts, personnel discussions, bilateral negotiation notes — **all offline**.
Press releases, public research, open-source development notes — cloud is fine.

---

## Tier 1: Free, Offline, Fully Capable

### Option A — WhisperX (Recommended for government use)
**What it does:** Transcribes audio with speaker labels ("Speaker 1 said X, Speaker 2 said Y"), word-level timestamps, and feeds into automated minutes generation.

**Cost:** Free
**Network required:** Internet only for one-time model download (~1GB total). After that: nothing.
**Platform:** Mac (Apple Silicon or Intel), Linux, Windows

**Setup — three commands:**
```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install torch torchaudio whisperx
# Accept 3 model licences at huggingface.co (details below) → get free token
```

**Run:**
```bash
# Just transcription (no speaker labels):
python3 brain_diarize.py meeting.wav --no-diarize

# Full diarization — who said what:
python3 brain_diarize.py meeting.wav --speakers 3
```

**Output:** Timestamped Markdown with speaker turns → feeds into `brain_summarize.py` for formal minutes.

**HuggingFace one-time licence acceptance** (free account required):
- huggingface.co/pyannote/speaker-diarization-3.1
- huggingface.co/pyannote/segmentation-3.0
- huggingface.co/pyannote/speaker-diarization-community-1

---

### Option B — MacWhisper (Easiest for Mac users)
**What it does:** GUI app. Drag audio file in → get transcript out. No terminal needed.

**Cost:** Free tier (basic transcription). Pro: $49 one-time for advanced features.
**Network required:** Zero after install.
**Platform:** macOS only

**Download:** [goodsnooze.gumroad.com/l/macwhisper](https://goodsnooze.gumroad.com/l/macwhisper)

**Best for:** Staff who are not comfortable with the terminal. Quick solo recordings. Personal meeting notes.

**Limitation:** No speaker diarization in free tier. No automatic minutes generation.

---

### Option C — macOS Built-in Dictation (Quickest for real-time)
**What it does:** Live speech-to-text as you type/speak. Works in any app — Word, Notes, email.

**Cost:** Free (built into macOS)
**Network required:** Zero for English (on-device Neural Engine).

**Enable:**
> System Settings → Keyboard → Dictation → On → "Use Enhanced Dictation" (offline model)

**Best for:** Dictating notes in real-time during a meeting. Not for transcribing recorded audio.

---

### Option D — whisper.cpp (For Raspberry Pi / Air-gapped Devices)
**What it does:** Exact same Whisper AI model, written in pure C++ with no Python dependencies. Designed for embedded and air-gapped systems.

**Cost:** Free
**Platform:** Raspberry Pi, Linux, any ARM/x86 machine

**Setup:**
```bash
git clone https://github.com/ggerganov/whisper.cpp
cd whisper.cpp && bash ./models/download-ggml-model.sh small.en && make -j4
whisper-cli -m models/ggml-small.en.bin -f meeting.wav
```

**Best for:** Embassy/mission hardware that never connects to internet. Per-desk Raspberry Pi deployment.

---

## Tier 2: Paid Apps with Offline Capability

| App | Price | Platform | Speaker ID | Offline? | Best for |
|-----|-------|----------|------------|----------|---------|
| **Superwhisper** | $8/mo | macOS | No | Yes | Hotkey dictation anywhere on screen |
| **Granola** | $10/mo | macOS | No | Partial | Clean UI, calendar integration |
| **Rewind AI** | $19/mo | macOS | No | Yes | Automatic always-on recording + search |

---

## Tier 3: Cloud-Based (For Non-Confidential Work Only)

| Tool | Price | Speaker ID | Notes |
|------|-------|------------|-------|
| **Otter.ai** | Free / $10/mo | Yes | Best free cloud option, integrates with Zoom |
| **Fireflies.ai** | Free / $10/mo | Yes | Joins meetings as a bot, auto-summary |
| **Zoom AI Companion** | Included in Zoom | Yes | Only for Zoom meetings |
| **Microsoft Copilot** | Requires M365 licence | Yes | Teams integration, good for GoI M365 users |
| **Google Meet transcription** | Included in Workspace | Partial | Auto-captions, no formal minutes |

**Do not use these for:** Bilateral diplomatic meetings, internal policy discussions, personnel matters, anything that would require a security clearance to discuss.

---

## Use Case Decision Tree

```
Is the content confidential / sensitive?
│
├─ YES → Use offline tools only
│         │
│         ├─ Need speaker attribution ("who said what")?
│         │   └─ YES → WhisperX (brain_diarize.py)
│         │   └─ NO  → MacWhisper (drag-drop) or brain_transcribe.py
│         │
│         └─ On a Raspberry Pi / air-gapped device?
│             └─ YES → whisper.cpp
│
└─ NO  → Cloud tools acceptable
          │
          ├─ Zoom/Teams meeting? → Otter.ai or Copilot/Meet built-in
          └─ In-person / audio file? → Otter.ai (free tier)
```

---

## The Full Pipeline (This Programme's Demo)

```
Record → Transcribe (WhisperX) → Diarize (pyannote) → Minutes (Ollama/qwen3)
   ↓              ↓                     ↓                        ↓
MacBook mic   timestamped .md      SPEAKER_0: ...          Formal minutes +
or audio file word-level           SPEAKER_1: ...          internal SOP memo
                                                            Knowledge graph
```

**Every step runs locally. No data leaves the device.**

Minutes generation uses **Ollama** (local LLM runtime) — runs on any Mac with 8GB RAM. One-time download per model, then fully offline.

### Ollama models available

| Model | Use case | RAM | Speed |
|-------|---------|-----|-------|
| `qwen3:4b` | **Default** — minutes + knowledge graph queries | 8 GB | ~3 min/meeting |
| `qwen3:8b` | Higher quality minutes — use on M-series Mac with 16GB | 16 GB | ~5 min/meeting |
| `gemma3:1b` | Fastest entity extraction, lighter hardware | 4 GB | ~1 min/meeting |
| `llama3.2:1b` | Lightweight fallback | 4 GB | ~1 min/meeting |

**Hindi / multilingual meetings:** Whisper transcribes Hindi natively (add `--language hi` flag). For minutes generation in Hindi, qwen3:4b has multilingual capability — results are usable but English minutes from Hindi audio are generally cleaner. Test on your specific use case.

Pull any model once: `ollama pull qwen3:4b`

### Run the UI (one command)

Open Terminal, paste this, press Enter:

```bash
cd ~/Downloads/"Claude Experiments"/Cola/"Agentic"/"AI-Second-Brain-—-Offline-Meeting-Transcription-Demo" && source .venv/bin/activate && python3 brain_ui.py
```

Browser opens automatically at `http://localhost:7860`

**To stop:** press `Ctrl+C` in the Terminal window.

---

## Hardware Reference

| Device | Cost | Best Model | Speed (30-min meeting) | Good for |
|--------|------|-----------|------------------------|----------|
| MacBook M-series | 0 (existing) | WhisperX small.en + qwen3:8b | ~3 min | Officer's personal device |
| Mac Mini M4 | ₹50,000 | WhisperX + qwen3:8b | ~2 min | Shared desk / central node |
| Raspberry Pi 5 (8GB) | ₹8,500 | whisper.cpp + qwen3:4b | ~8 min | Per-desk, air-gapped, disposable |
| iPhone (English) | 0 (existing) | On-device ASR | Real-time | Dictating notes only |

---

## Summary: What to Use When

| Scenario | Tool | Data stays on-device? |
|----------|------|-----------------------|
| Recording a bilateral meeting | WhisperX + brain_pipeline.py | ✅ Yes |
| Quick personal voice note | iPhone dictation | ✅ Yes |
| Transcribing a recorded interview | MacWhisper | ✅ Yes |
| Air-gapped embassy device | whisper.cpp + Ollama | ✅ Yes |
| Public Zoom webinar notes | Otter.ai / Zoom Companion | ❌ No (acceptable) |
| Classified cable dictation | macOS Enhanced Dictation | ✅ Yes |

---

*Prepared for AI Second Brain Programme · May 2026*
*Technology: WhisperX, pyannote.audio, Ollama, faster-whisper — all open-source*
