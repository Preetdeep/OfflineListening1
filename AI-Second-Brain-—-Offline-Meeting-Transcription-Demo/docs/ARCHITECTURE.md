# AI Second Brain — Architecture & Pitch Document

## Status: Working Demo on MacBook Pro

---

## 1. What It Does

A diplomatic officer walks into a meeting 📱 → starts recording → meeting ends → **within 5 minutes** they have:

| Deliverable | Format | Time |
|---|---|---|
| Full transcript | Text + Markdown (with timestamps) | 30s-3min |
| Diplomatic meeting minutes | Formal ministry-style structured doc | 30-60s |
| Internal action memo (SOP) | Crisp, one-page brief for file | 30-60s |
| WhatsApp-ready summary | Clipboard → paste to chat | Instant |
| Q&A on transcript | Ask questions, get answers from the transcript | 10-20s per question |

**Everything runs on-device. Nothing touches the cloud. No internet required after setup.**

---

## 2. The Stack (Current Demo)

```
┌──────────────────────────────────────────────────────┐
│                 OFFLINE PIPELINE                      │
│                                                       │
│  iPhone/Mic ──→ Audio File (.m4a/.wav/.mp3)          │
│                     │                                 │
│                     ▼                                 │
│  ┌──────────────────────────────────┐                │
│  │  WhisperX (faster-whisper +      │                │
│  │  wav2vec2 word alignment)         │               │
│  │  490MB + 360MB models, CPU/MPS    │               │
│  │  Transcription: ~5s per 5min      │               │
│  │  Word-level timestamps            │               │
│  └──────────────┬───────────────────┘                │
│                     │                                 │
│                     ▼                                 │
│  ┌──────────────────────────────────┐                │
│  │  pyannote/speaker-diarization-3.1│                │
│  │  "Who said what" per turn         │               │
│  │  Requires HuggingFace token       │               │
│  │  (one-time licence accept)        │               │
│  └──────────────┬───────────────────┘                │
│                     │                                 │
│                     ▼                                 │
│  ┌──────────────────────────────────┐                │
│  │  Ollama + qwen3:8b               │                │
│  │  5GB, 8B params, GGUF Q4         │                │
│  │  Meeting minutes: 30-40s         │                │
│  │  Q&A responses: 10-20s           │                │
│  └──────────────┬───────────────────┘                │
│                     │                                 │
│                     ▼                                 │
│  ┌──────────────────────────────────┐                │
│  │  Output:                          │               │
│  │  • Markdown minutes (with speakers│               │
│  │  • Internal SOP memo              │               │
│  │  • WhatsApp-ready summary         │               │
│  │  • Full diarized transcript       │               │
│  └──────────────────────────────────┘                │
│                                                       │
│  INPUT: Audio file                                    │
│  OUTPUT: Structured minutes + Q&A capability          │
│  NETWORK: None (after initial model download)         │
└──────────────────────────────────────────────────────┘
```

---

## 3. Hardware Options for Deployment

### Option A: Existing Laptop (Current Demo)
- **Cost**: ₹0 (uses officer's issued laptop)
- **Requirements**: 16GB RAM, M1/M2/M3 Mac or modern Intel, 20GB free disk
- **Pros**: Zero hardware procurement, immediate deployment
- **Cons**: Drains battery during transcription, competes with other apps

### Option B: Raspberry Pi 5 ($80 + peripherals)
- **Specs**: 8GB RAM, quad-core ARM, NVMe SSD
- **What it runs**: whisper.cpp + Ollama (with 4B model) + Python pipeline
- **Pros**: Dedicated, always-on, <$150 total, air-gapped by design, Singapore MFA model
- **Cons**: Slower (5-8min for 30min meeting), needs separate monitor/keyboard

### Option C: Mac Mini M4 ($600)
- **Specs**: 16GB unified memory, M4 chip
- **What it runs**: faster-whisper + Ollama (8B model) + full pipeline
- **Pros**: Fastest option (<2min for 30min meeting), runs 8B models comfortably, familiar macOS
- **Cons**: Higher cost per desk, overkill for transcription alone

### Option D: Hybrid (Recommended)
```
┌──────────────────────────────────────────┐
│  PER OFFICER DESK                         │
│  ┌────────────────────┐                  │
│  │  Raspberry Pi 5     │   $80           │
│  │  whisper.cpp + Ollama│                │
│  │  (4B model, offline) │                │
│  └────────┬───────────┘                  │
│           │                               │
│           │ Local WiFi / Ethernet          │
│           ▼                               │
│  ┌────────────────────┐                  │
│  │  WhatsApp Bridge    │   on Pi          │
│  │  (baileys / whatsapp-web.js)          │
│  └────────────────────┘                  │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│  CENTRAL (per embassy/division)           │
│  ┌────────────────────┐                  │
│  │  Mac Mini M4        │   $600          │
│  │  Ollama (8B model)  │                 │
│  │  Knowledge Graph DB │                 │
│  │  (SQLite + LanceDB) │                 │
│  └────────────────────┘                  │
│  For: complex queries, cross-meeting     │
│  synthesis, briefing generation          │
└──────────────────────────────────────────┘
```

**Per-desk cost: ~$150 (Pi + accessories). Central node: $600. Total for a 5-officer embassy: ~$1,350.**

---

## 4. Security Architecture

```
┌─────────────────────────────────────────────────┐
│              AIR-GAPPED CORE                     │
│                                                   │
│  All transcription, summarization, and Q&A       │
│  happens inside this boundary.                   │
│                                                   │
│  IN:  Audio file (via USB/local transfer)        │
│  OUT: Markdown files (via USB/local transfer)    │
│                                                   │
│  ◄── NO CLOUD API CALLS                          │
│  ◄── NO INTERNET REQUIRED                        │
│  ◄── ALL MODELS RUN LOCALLY                      │
│  ◄── TRANSCRIPTS NEVER LEAVE DEVICE              │
│                                                   │
│  MODELS:                                          │
│  • faster-whisper (MIT license, offline)         │
│  • Ollama + qwen3/llama (Apache 2.0 / MIT)      │
│                                                   │
│  The only network call is ONE-TIME:              │
│  • Model download from HuggingFace (can be       │
│    done via NIC VPN, then air-gap restored)      │
└─────────────────────────────────────────────────┘
```

**Singapore comparison**: Singapore's MFA used Raspberry Pi + local whisper + local embeddings. We match and extend that architecture, adding structured minutes generation and Q&A.

---

## 5. What It Can Do Today (Demo)

| Feature | Status | Demo Command |
|---|---|---|
| Record meeting | ✅ | `python3 brain_pipeline.py --mic 120` |
| Transcribe audio file | ✅ | `python3 brain_transcribe.py meeting.wav` |
| Transcribe WITH speaker labels | ✅ | `source .venv/bin/activate && python3 brain_diarize.py meeting.wav --hf-token hf_xxx` |
| Transcribe without diarization | ✅ | `source .venv/bin/activate && python3 brain_diarize.py meeting.wav --no-diarize` |
| Generate diplomatic minutes | ✅ | `python3 brain_summarize.py transcript.txt` |
| Generate internal SOP | ✅ | `python3 brain_summarize.py transcript.txt --format sop` |
| Full pipeline (audio → minutes) | ✅ | `python3 brain_pipeline.py meeting.wav --sop` |
| Chat with transcript | ✅ | `python3 brain_chat.py transcript.txt` |
| WhatsApp bridge | ✅ | `python3 brain_whatsapp.py --once` |
| Watch folder auto-process | ✅ | `python3 brain_watch.py` |

---

## 6. What Comes Next (Phase 2)

| Feature | Effort | Value | Status |
|---|---|---|---|
| **Knowledge Graph** — Link meetings across time, track commitments | 2 weeks | High | Pending |
| **Morning Briefing** — Auto-generate daily brief from news + past meetings | 1 week | High | Pending |
| **Speaker Diarization** — "Who said what" in multi-person meetings | — | Medium | ✅ Done (brain_diarize.py) |
| **Cross-lingual** — Hindi/English mixed meetings, auto-translate | 3 weeks | High | Pending |
| **WhatsApp-native interface** — Record → send audio note → get minutes back | 1 week | High | Pending |
| **Cable-ready** — Classified network deployment, STQC/MeitY clearance | 4-6 weeks | Essential | Pending |

---

## 7. The Pitch — One Paragraph

> "Every diplomatic meeting produces two things: notes someone types from memory, and decisions that get lost in WhatsApp threads. We're building a fully offline AI assistant that records, transcribes, and produces structured meeting minutes — in under five minutes, on a device that never connects to the internet. Singapore's MFA has a version of this running on Raspberry Pis. India's should be better. Here's the working prototype — on my laptop, right now."

---

## 8. References

- **Singapore MFA NanoClaw**: Dr. Vivian Balakrishnan's open-source AI assistant — [GitHub Gist](https://gist.github.com/VivianBalakrishnan/a7d4eec3833baee4971a0ee54b08f322)
- **OpenClaw**: General-purpose AI agent framework — [GitHub](https://github.com/openclaw/openclaw)
- **faster-whisper**: CTranslate2-based Whisper, 4x faster than OpenAI Whisper — [GitHub](https://github.com/SYSTRAN/faster-whisper)
- **Ollama**: Local LLM runtime — [ollama.com](https://ollama.com)
- **Graphiti**: Temporal knowledge graph — [GitHub](https://github.com/getzep/graphiti)

---

*Built by DrP · April 2026 · Version 0.1 (Demo)*
