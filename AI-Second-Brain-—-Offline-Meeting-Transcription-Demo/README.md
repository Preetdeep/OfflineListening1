# AI Second Brain — README
### From: Claude · To: DrP · May 2026

---

## Quick Index

| What you want | Where it is |
|---|---|
| Run the full pipeline | [→ Run it](#run-it) |
| Run WITH speaker labels | [→ Diarization](#diarization-who-said-what) |
| What files do what | [→ File Map](#file-map) |
| What's installed where | [→ Environment](#environment) |
| Is Ollama needed? | [→ Yes](#ollama-models) |
| iPhone dictation status | [→ Confirmed offline](#iphone-dictation) |
| Handout for participants | `PARTICIPANT_HANDOUT.md` |
| Architecture overview | `ARCHITECTURE.md` |
| Pi deployment guide | `RASPBERRY_PI_GUIDE.md` |

---

## Status at Handoff

| Component | Status | Notes |
|---|---|---|
| `faster-whisper` transcription | ✅ Working | `brain_transcribe.py` — Python 3.14 global env |
| `WhisperX` transcription | ✅ Working | `brain_diarize.py` — `.venv` (Python 3.12) |
| Word-level alignment | ✅ Working | wav2vec2 model cached at `~/.cache/torch/` |
| Speaker diarization | ⚠️ One step remaining | Accept one more HF model gate (below) |
| Meeting minutes (Ollama) | ✅ Working | `brain_summarize.py` — qwen3:8b already installed |
| Full pipeline | ✅ Working | `brain_pipeline.py` |
| WhatsApp bridge | ✅ Working | `brain_whatsapp.py` |

---

## Run It

### Full pipeline (audio → minutes):
```bash
cd "AI-Second-Brain-—-Offline-Meeting-Transcription-Demo"
python3 brain_pipeline.py audio_in/test_meeting.wav --sop
```

### Record from mic → minutes:
```bash
python3 brain_pipeline.py --mic 120   # records 2 minutes
```

### Just transcription (no minutes):
```bash
python3 brain_transcribe.py meeting.wav
```

### Chat with a transcript:
```bash
python3 brain_chat.py transcripts/my_meeting.txt
```

---

## Diarization (Who Said What)

This is the new capability added in this session.

**Uses:** `.venv` (Python 3.12 + WhisperX + pyannote.audio)

### One remaining step:
Accept the gated model at **[huggingface.co/pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)**

(You already accepted: pyannote/speaker-diarization-3.1 and pyannote/segmentation-3.0)

Your HF token is in `~/.zshrc` as `HF_TOKEN`. It's loaded automatically in new terminals.

### Run diarization:
```bash
source .venv/bin/activate

# With speaker labels (needs HF token):
python3 brain_diarize.py audio_in/test_meeting.wav --speakers 2

# Without speaker labels (no token needed, still word-level timestamps):
python3 brain_diarize.py audio_in/test_meeting.wav --no-diarize
```

### Output format (diarized):
```
**[0.0s] SPEAKER_0**
  Good morning, everyone. This is a meeting about...

**[7.1s] SPEAKER_1**
  The Singapore side has proposed the week of June 15...
```

### Then pipe into minutes:
```bash
python3 brain_summarize.py transcripts/my_meeting_diarized.txt
```

---

## File Map

```
AI-Second-Brain.../
│
├── brain_pipeline.py       ← START HERE. Full end-to-end (audio → minutes)
├── brain_transcribe.py     ← Transcription only (faster-whisper, Python 3.14 OK)
├── brain_diarize.py        ← NEW: Transcription + speaker labels (needs .venv)
├── brain_summarize.py      ← Minutes/SOP generation (needs Ollama running)
├── brain_chat.py           ← Q&A on a transcript
├── brain_watch.py          ← Watch folder, auto-process new audio files
├── brain_whatsapp.py       ← WhatsApp summary bridge
│
├── audio_in/             ← Drop your .wav/.m4a/.mp3 files here
├── transcripts/          ← Output: timestamped .md and .txt files
├── minutes/              ← Output: formal minutes and SOP memos
│
├── .venv/                ← Python 3.12 venv for WhisperX/diarization
│                            Activate: source .venv/bin/activate
│
├── ARCHITECTURE.md       ← Technical architecture, hardware options, Phase 2 roadmap
├── RASPBERRY_PI_GUIDE.md ← Full Pi deployment guide (₹8,500/desk option)
├── PARTICIPANT_HANDOUT.md← NEW: Crisp handout for programme participants
├── requirements.txt      ← NEW: All Python dependencies for .venv
└── README.md             ← This file
```

---

## Environment

### Two Python environments coexist:

| Env | Python | Activate | Used by |
|-----|--------|----------|---------|
| **Global** (homebrew) | 3.14 | `python3` | `brain_pipeline.py`, `brain_transcribe.py`, `brain_summarize.py`, `brain_chat.py` |
| **`.venv`** | 3.12 | `source .venv/bin/activate` | `brain_diarize.py` only |

**Why two?** PyTorch (required by WhisperX) does not yet support Python 3.14. The `.venv` pins 3.12 for the diarization stack. Everything else works fine on 3.14.

### Key packages in `.venv`:
- `whisperx 3.8.5` — transcription + word alignment
- `pyannote.audio 4.0.4` — speaker diarization
- `torch 2.8.0` — MPS (Apple Neural Engine) available, falls back to CPU
- `faster-whisper 1.2.1` — CTranslate2 backend

---

## Ollama Models

**Yes, Ollama is required for meeting minutes.** `brain_summarize.py` calls it via local HTTP API.

Already installed on your machine:
```
qwen3:8b    (5.2GB) ← default, best quality
qwen3:4b    (2.5GB) ← faster, slightly lower quality
gemma3:1b   (815MB) ← for Pi or low-memory use
llama3.2:1b (1.3GB) ← alternative lightweight
```

**Ollama must be running** when you use the pipeline:
```bash
ollama serve   # start in background if not already running
```

To use a smaller/faster model:
```bash
python3 brain_pipeline.py meeting.wav --model qwen3:4b
```

---

## iPhone Dictation

**Confirmed: English dictation is on-device (offline) on iOS.**

How it works: Apple Neural Engine handles ASR locally for English. Verified by testing in Airplane Mode — dictation continues to work.

**Caveat:** Hindi + English code-switching (Hinglish) falls back to cloud. For pure English: fully offline.

**For recording meetings:** Use Voice Memos (offline) → AirDrop WAV to Mac → drop into `audio_in/` → run pipeline. Total lag: 2 minutes.

---

## Known Issues / Warnings (Non-blocking)

| Warning | Cause | Action needed |
|---|---|---|
| `torchcodec: Library not loaded` | FFmpeg in .venv doesn't match system FFmpeg | None — whisperx uses `soundfile` as fallback, works fine |
| `MPS error, retrying on CPU` | Apple Silicon MPS has a WhisperX compatibility issue in 3.8.x | None — auto-fallback to CPU, still fast |
| `Lightning checkpoint upgrade` | pyannote model checkpoint format | None — models still work, just a cosmetic warning |

---

## What's Next (Phase 2)

| Feature | Effort | Notes |
|---|---|---|
| Knowledge Graph | 2 weeks | Graphiti/LanceDB — link commitments across meetings |
| Morning Briefing | 1 week | Auto-brief from prior meetings + RSS/news |
| Hindi/English cross-lingual | 3 weeks | Use `whisper-large-v3` with `language="hi"` |
| WhatsApp-native audio note → minutes | 1 week | Send voice note to bot → get minutes back |
| Screen recording integration | 2 weeks | Capture screen + audio for training demos |
| Instagram/Reels auto-posting | Ready | `instagram_poster.py` exists, needs Meta token |

---

## Security Reminder

This pipeline was built with air-gap deployment in mind. The rule:

> After first-time model download, **nothing ever leaves the device.**

- No API keys required at runtime (Ollama is local HTTP)
- Transcripts written to local `.md`/`.txt` only
- The only network dependency: Ollama's `localhost:11434` (local process)
- HF token needed only for diarization model download, not at runtime

For Pi/embassy deployment: download models once via NIC VPN, then air-gap the device. All Python scripts work identically.

---

*README written by Claude · Session: May 12, 2026*
*Working directory: `Claude Experiments/Cola/Agentic/AI-Second-Brain.../`*
