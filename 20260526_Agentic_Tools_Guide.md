# AI Agentic Tools Directory & Strategic Guide for Government
### Date: 2026-05-26 | Status: Actionable Guide for SSIFS Brain Project

---

## 1. The Dictation & Transcription Landscape (Cloud vs. Local)

### Built-in & Cloud-Based Tools (Public/Unclassified Work)
* **Apple macOS Built-in Dictation**
  * **What it does:** Real-time speech-to-text as you speak, working directly in any application (Word, Notes, etc.).
  * **Local Processing:** Yes, using the Apple Neural Engine (offline) for English. 
  * **Where to get it:** Pre-installed on macOS (`System Settings → Keyboard → Dictation`).
  * **The Catch:** Highly optimized for English; not suitable for transcribing pre-recorded multi-speaker audio.
* **Otter.ai / Fireflies.ai / Zoom AI Companion**
  * **What they do:** Cloud-based transcription services. Fireflies and Otter join meetings as bots, record, transcribe, and output structured summaries.
  * **Where to get it:** [otter.ai](https://otter.ai), [fireflies.ai](https://fireflies.ai)
  * **Security Warning:** **Strictly Cloud.** Under no circumstances should these be used for confidential bilateral, policy, or diplomatic discussions. 

### Local Offline Transcription Models (Confidential Work)
Because diplomatic work requires complete confidentiality, offline local models are the standard for government work. They require no internet connection after installation.

* **MacWhisper**
  * **What it does:** A sleek macOS desktop app. Drag-and-drop any audio file, and it transcribes it locally using OpenAI's Whisper model.
  * **Where to download:** [goodsnooze.gumroad.com/l/macwhisper](https://goodsnooze.gumroad.com/l/macwhisper)
  * **Example Prompt for Summary (if using Pro version):**
    > "Clean up the following transcript, remove any filler words, and summarize the key agreements in a diplomatic memorandum format."
* **TranscribeX** *(Installed on your system)*
  * **What it does:** Locally processed audio-to-text transcription engine with macOS integration. 
  * **Where to download:** Available on the Mac App Store.
* **WhisperX (Advanced Command-Line)**
  * **What it does:** Re-aligns words to timestamps and runs speaker diarization (who said what, speaker diarization).
  * **Local Processing:** 100% offline.
  * **Where to download:** Open-source via GitHub (`pip install whisperx`).
* **whisper.cpp**
  * **What it does:** Lightweight, zero-dependency C++ port of Whisper.
  * **Best for:** Air-gapped Raspberry Pi setups or embassy desks with older hardware.
  * **Where to download:** [github.com/ggerganov/whisper.cpp](https://github.com/ggerganov/whisper.cpp)

> [!IMPORTANT]
> **The Language Caveat:**
> While these models (especially Whisper) support multilingual transcription including Hindi, they are **inherently trained on English datasets**. Multilingual audio runs through a translation step. For this work:
> 1. In mixed Hindi-English meetings, Whisper's output is highly readable, but generating subsequent minutes in English yields the most structured and reliable diplomatic summaries.
> 2. Ensure you lock the model language (e.g. using the initial prompt `"This is a meeting transcript in English."` or the `--language hi` flag) to prevent the model from hallucinating in random foreign alphabets during periods of low-quality audio or long silences.

---

## 2. Health Management Module (Self-Help Health Repo)

Personal health management for diplomats (who travel frequently and experience high-stress environments) can be structured securely using a three-tier setup:

```
┌────────────────────────────────────────────────────────┐
│               HEALTH MODULE SYSTEM DESIGN              │
│                                                        │
│  1. Structured Thread (Q&A)  ──→ Personal Health LLM   │
│                                                        │
│  2. Report Uploads (PDF OCR) ──→ Secure Local Parser   │
│                                                        │
│  3. Apple Health Data Sync   ──→ Secure API Gateway    │
│                                  (e.g., Perplexity/Ollama)│
└────────────────────────────────────────────────────────┘
```

### Setup 1: Simple Q&A Thread (Daily Log)
* **How it works:** A chat thread where the diplomat logs daily symptoms, stress levels, travel fatigue, or diet.
* **Example Prompt:**
  > "I have flown across 3 time zones today, slept only 4 hours, and feel a slight headache. Suggest a schedule for my meals and sleep to adapt to Paris time without relying on heavy sleep medication."

### Setup 2: Project Report Uploads
* **How it works:** Digitizing health records. The diplomat uploads PDFs of blood tests or medical diagnostics. An offline parser extracts values and tracks them historically.
* **Example Prompt (Local LLM):**
  > "Read this PDF blood report. Extract the lipid profile, compare it with my test from 6 months ago, and highlight any values that are trending out of range."

### Setup 3: Apple Health Connected to Perplexity / Secure LLMs
* **How it works:** Exporting Apple Health database metrics (sleep cycles, resting heart rate, step count) and feeding them to an analytical engine like Perplexity for personalized health coaching.
* **Tool to Bridge Apple Health:** Use **QS Access** or **Health Export** (available on the iOS App Store) to convert Apple Health database items into a CSV format.
* **Where to analyze:** Upload the CSV to a secure instance of Perplexity Pro or run it locally through Ollama using Python.
* **Example Prompt (for Perplexity/Local LLM):**
  > "Analyze my sleep and heart rate variability (HRV) data from the past month. Cross-reference this with high-intensity work weeks to show my stress-recovery ratio and suggest lifestyle adjustments."

---

## 3. Second Brain (Offline Meeting Transcriptions & Knowledge Graphs)

The AI Second Brain is already built in your project directory (`AI-Second-Brain-—-Offline-Meeting-Transcription-Demo`). It is designed to ensure **no data leaves your local device**.

### Installed Tools & Components
* **Meetily (meetily.app)** *(Installed on your system)*
  * **What it does:** Local calendar, meeting scheduler, and notes manager that helps capture structures prior to and during meetings.
* **The Offline Pipeline (`brain_pipeline.py`)**
  * **Step 1:** Record/upload audio.
  * **Step 2:** Transcribe via **MLX Whisper** (highly optimized for Apple Silicon Neural Engine to run 4x faster).
  * **Step 3:** Diarize via **pyannote.audio** (speaker diarization: Speaker 0, Speaker 1, etc.).
  * **Step 4:** Extract entities (People, Commitments, Topics, Decisions, Follow-ups) using a local LLM via **Ollama** (`qwen3:4b`).
  * **Step 5:** Write to a local SQLite database (`knowledge_graph.db`).
  * **Step 6:** Query the database using natural language (Gradio UI at `localhost:7860`).

### Example Prompt to Query Your Local Second Brain (Gradio UI):
> "What commitments did the French delegation make regarding defense technology transfers in our last three meetings, and who is the designated follow-up person?"

---

## 4. Geopolitical Overnight Horizon Scanner

### Can we build a custom "WorldMonitor.app"?
**Yes, absolutely.** You do not need to rely on static Google Alerts or manual searches. We can build an autonomous scanner designed specifically for a diplomatic use case.

### Use Case Scenario: Ambassador of India to France
The Ambassador needs a curated, high-context intelligence briefing at 7:00 AM every morning covering:
1. India-France bilateral relations (defense deals, space cooperation, G20 agreements).
2. Trade barriers, tariff changes, or maritime policy shifts in the EU.
3. Mentions of critical keywords (e.g., "IMEC", "Rafale", "Scorpene", "Strategic Partnership").
4. Shifts in French domestic politics that might affect foreign policy.

### How we build it (Technical Architecture):
```
  ┌────────────────────────────────────────────────────────┐
  │                 WORLD MONITOR PIPELINE                 │
  └───────────────────────────┬────────────────────────────┘
                              │ Scheduled Run (Cron @ 5AM)
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 1. DATA SOURCES:                                       │
  │    • Google News RSS feeds (custom URL strings)        │
  │    • Perplexity Search API (deep geopolitical queries)  │
  │    • French Official Bulletins (Journal Officiel RSS)   │
  └───────────────────────────┬────────────────────────────┘
                              │ JSON raw payloads
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 2. DIPLOMATIC FILTER (Local Ollama / Secure API):      │
  │    Filters out daily noise, sports, general lifestyle.  │
  │    Categorizes events by Strategic, Economic, or Trade.│
  └───────────────────────────┬────────────────────────────┘
                              │ Summarized Draft
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 3. DELIVERY AGENT:                                     │
  │    • Formats into a 1-page Briefing Memo               │
  │    • Sends a structured WhatsApp message to Ambassador │
  └────────────────────────────────────────────────────────┘
```

### The Alternatives to Google Alerts
* **Google Alerts:** Too broad, contains excessive spam, and cannot do semantic filter sweeps.
* **Perplexity Search API:** Excellent for running targeted, multi-perspective geopolitical questions overnight.
* **GDELT Project (gdeltproject.org):** A massive, free global database of society that monitors news in over 100 languages, updating every 15 minutes. It is perfect for tracking political instability and international relations anomalies.

---

## 5. Stacking & Multi-Agent Workflows (Agentic Chains)

"Stacking" is the practice of linking specialized agents sequentially so the output of one agent becomes the context for the next.

```
┌─────────────────┐      ┌──────────────────┐      ┌──────────────────┐      ┌─────────────────┐
│  Agent 1:       │ ───> │  Agent 2:        │ ───> │  Agent 3:        │ ───> │  Agent 4:       │
│  The Scraper    │      │  The Synthesizer │      │  The Translator  │      │  The Presenter  │
│  (Gathers news) │      │  (Drafts brief)  │      │  (Translates)    │      │  (HeyGen Video) │
└─────────────────┘      └──────────────────┘      └──────────────────┘      └─────────────────┘
```

### Example Stack Workflow (Ambassador's Briefing Video):
1. **Agent 1 (Scraper):** Gathers overnight French policy updates regarding India.
2. **Agent 2 (Geopolitical Analyst):** Synthesizes the raw news into a crisp, highly confidential 3-point bulletin.
3. **Agent 3 (Diplomatic Translator):** Translates it into highly refined French or diplomatic Hindi.
4. **Agent 4 (Media Presenter):** Feeds the translated text via API to **HeyGen** (or an open-source local alternative like **SadTalker**).
5. **Output:** A lifelike AI avatar video of the Ambassador's virtual chief of staff delivering the 90-second briefing, delivered directly to their phone at 7:30 AM.

---

## 6. The Web Scraping & Social Feed Challenge (X/Twitter & beyond)

Platforms like X (formerly Twitter) have strict anti-scraping paywalls and security limits that block standard scraping scripts. 

### How to Bypass / Workarounds:
* **The X API (Official):** Highly restricted and expensive, but the only fully legal/stable path for enterprise integration.
* **Playwright / Puppeteer (Local Browser Automation):** 
  * **How it works:** A local python script starts an instance of Google Chrome using Playwright, logs into a researcher/disposable X account, and scrolls through specific lists/feeds to capture tweets as text.
  * **Advantage:** Bypasses basic API blocks because it mimics human behavior.
* **Aggregator APIs (Third-Party):**
  * **Feedly API / RSS feeds:** Bridge social media accounts into standard RSS feeds using services like **RSS.app** or **Bridge-It**.
  * **Apify (apify.com):** Exposes pre-built X scrapers that run in the cloud and return JSON datasets of specific accounts, hashtags, or keywords.

---

## 7. Running LLMs Locally (Using Ollama)

**Ollama** is the premier tool for hosting open-source Large Language Models locally on your MacBook Pro or central embassy hardware.

### Setup and Download
1. **Download Ollama:** [ollama.com](https://ollama.com) (or launch the `Ollama.app` already in your Applications folder).
2. **Launch Terminal & Pull a Model:**
   ```bash
   ollama pull qwen3:4b       # Excellent for light hardware (4GB RAM) & structured tasks
   ollama pull qwen3:8b       # Recommended for standard 16GB RAM Macs
   ollama pull llama3.2:1b    # Ultra-lightweight fallback
   ```

### Operational Prompts for Local Models
To extract value from a raw, local text document, use these structured prompts:

#### Prompt 1: Extraction of Action Items (For SQLite DB)
> "Analyze the following raw meeting transcript. Extract all action items, commitments, and deadlines. Format the output STRICTLY as a valid JSON array with the keys: 'speaker', 'action_item', 'deadline', and 'context'."

#### Prompt 2: Diplomatic Telegram/Cable Draft
> "Based on the transcript below, draft a formal diplomatic telegram (cable) from the Embassy of India in France to Headquarters in New Delhi. Use professional, objective, and dense diplomatic language. Organize by: 1. Strategic Summary, 2. Key Discussion Points, 3. Proposed Next Steps."

---

## 8. Master Directory of Tools

| Tool Name | Core Function | Security Tier | Download Link / Location | Example Prompt |
|:---|:---|:---|:---|:---|
| **Ollama** | Runs advanced LLMs locally (Qwen, Llama). | 🟢 **100% Offline** | [ollama.com](https://ollama.com) or Applications folder | `ollama run qwen3:8b "Draft a brief on IMEC."` |
| **MacWhisper** | Drag-and-drop local audio transcription. | 🟢 **100% Offline** | [goodsnooze.gumroad.com/l/macwhisper](https://goodsnooze.gumroad.com/l/macwhisper) | *Drag audio in, select "Export to Markdown"* |
| **TranscribeX** | macOS-native offline dictation & transcription. | 🟢 **100% Offline** | Mac App Store / Applications folder | *Used for local dictation sweeps* |
| **Meetily** | Calendar, scheduling, and structured notes manager. | 🟢 **100% Offline** | Applications folder | *Syncs offline calendars with local agent vaults* |
| **WhisperX** | Multi-speaker diarization and word alignment. | 🟢 **100% Offline** | GitHub (Python command-line package) | `python3 brain_diarize.py meeting.wav --speakers 3` |
| **Perplexity** | Deep research, web searches, and file analysis. | 🟡 **Cloud (Public)** | [perplexity.ai](https://perplexity.ai) | "Summarize the French Senate's latest stance on defense technology exports." |
| **Apify** | Scrapes X (Twitter), LinkedIn, and news portals. | 🟡 **Cloud (Public)** | [apify.com](https://apify.com) | *Set keywords: 'India France Defense'* |
| **HeyGen** | Generates photo-realistic AI avatars from text briefs. | 🟡 **Cloud (Public)** | [heygen.com](https://heygen.com) | *Input overnight scanner script to create briefing video* |
| **GDELT** | Global news and event database across 100+ languages. | 🟢 **Open-Source Data** | [gdeltproject.org](https://gdeltproject.org) | *Query database for regional security alerts in West Europe* |

---

*Document prepared by Antigravity AI for the Agentic AI Second Brain Programme.*
