# MEA AI Second Brain — Raspberry Pi 5 Deployment Guide

## Can we actually do this on a Raspberry Pi?

**Yes. This is exactly what Singapore MFA runs.** Their NanoClaw reference architecture uses Raspberry Pi 5 as the per-desk device. We can do the same — and better.

---

## Pi 5 vs MacBook: What Changes

| Component | MacBook (current) | Raspberry Pi 5 |
|---|---|---|
| Transcription engine | faster-whisper (Python) | whisper.cpp (C++, native ARM) |
| Transcription speed | ~10s per 5min audio | ~45s per 5min audio |
| LLM | qwen3:8b (4GB) | qwen3:4b (2GB) or llama3.2:1b (1GB) |
| LLM speed | 30-40s per generation | 60-90s per generation |
| RAM | 16GB+ | 8GB |
| Storage | 512GB+ | 64GB microSD or NVMe SSD |
| OS | macOS | Raspberry Pi OS (Debian) or Ubuntu |
| Cost per desk | ₹1,50,000+ | ₹8,500 (Pi 5 + accessories) |

---

## Shopping List (per desk)

| Item | Cost (INR) |
|---|---|
| Raspberry Pi 5 (8GB) | ₹6,500 |
| 64GB microSD (Samsung EVO) | ₹500 |
| Official Pi 5 power supply | ₹800 |
| Micro HDMI cable | ₹300 |
| Aluminum case (passive cooling) | ₹400 |
| **Total** | **₹8,500** |

Optional: NVMe SSD HAT + 256GB NVMe for faster storage: +₹3,500

---

## Pi Setup (One-time)

```bash
# 1. Flash Raspberry Pi OS Lite (64-bit) to microSD
#    Use Raspberry Pi Imager on Mac: https://www.raspberrypi.com/software/

# 2. Boot Pi, connect via SSH
ssh pi@raspberrypi.local

# 3. Install dependencies
sudo apt update && sudo apt upgrade -y
sudo apt install -y git build-essential cmake ffmpeg python3-pip

# 4. Install whisper.cpp
git clone https://github.com/ggerganov/whisper.cpp
cd whisper.cpp
bash ./models/download-ggml-model.sh small.en
make -j4
sudo make install

# 5. Install Ollama (ARM64 build)
curl -fsSL https://ollama.com/install.sh | sh

# 6. Pull a smaller model (4B or 1B — Pi can handle these)
ollama pull qwen3:4b
ollama pull llama3.2:1b

# 7. Copy our Python scripts
scp -r mea_*.py pi@raspberrypi.local:~/mea_second_brain/

# 8. Install Python deps (no faster-whisper on Pi — we use whisper.cpp)
pip3 install requests

# 9. Test
echo "Testing transcription..." | say -o test.aiff
ffmpeg -i test.aiff -ar 16000 -ac 1 test.wav
whisper-cli -m models/ggml-small.en.bin -f test.wav
# → "Testing transcription..."
```

---

## Architecture: Pi Edition

```
┌─────────────────────────────────────────┐
│         RASPBERRY PI 5 (per desk)        │
│                                           │
│  Audio In ──→ whisper.cpp ──→ transcript │
│                  (small.en, C++)          │
│                                           │
│  Transcript ──→ Ollama ──→ minutes       │
│                  (qwen3:4b)               │
│                                           │
│  Minutes ──→ WhatsApp Bridge             │
│              (whatsapp-web.js / baileys)  │
│                                           │
│  STORAGE: SQLite + Markdown              │
│  OS: Raspberry Pi OS Lite (headless)     │
│  POWER: 5V/5A USB-C                      │
│  NETWORK: WiFi (local only, air-gapped)  │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│      CENTRAL NODE (per embassy)          │
│      Mac Mini M4 or Intel NUC            │
│                                           │
│  Ollama (qwen3:8b) — complex queries     │
│  Graphiti — temporal knowledge graph     │
│  LanceDB — vector search across meetings │
│  Morning Brief Generator                 │
└─────────────────────────────────────────┘
```

---

## Pros of Pi

1. **Cheap** — ₹8,500/desk. 10 desks = ₹85,000. One MacBook = ₹1,50,000.
2. **Disposable** — No classified data risk. If compromised, flash new SD card.
3. **Dedicated** — Runs only the AI pipeline. No distractions, no competing apps.
4. **Air-gapped by design** — No WiFi needed after setup. Transfer audio via USB.
5. **Singapore precedent** — MFA Singapore already uses this architecture. Proven.
6. **Physical security** — Tiny device, can be locked in a drawer when not in use.

## Cons of Pi

1. **Slower** — 3-5x slower than MacBook for transcription.
2. **Smaller model** — qwen3:4b (2GB) vs qwen3:8b (4GB). Minutes quality slightly lower.
3. **No GPU acceleration** — CPU-only. M-series Macs have Neural Engine.
4. **More setup** — Need to flash OS, install deps, configure. Not plug-and-play.

---

## Recommended Path

**Phase 1 (now)**: Demo on MacBook. Prove it works.
**Phase 2 (pilot)**: 2-3 Raspberry Pi 5s for a small embassy/division. 4-week trial.
**Phase 3 (scale)**: 10+ Pis across missions. Add central knowledge graph.
