# Offline Listening: an offline "second brain" for meetings (MEA AI programme)

Materials from Dr Preet Deep Singh's May 2026 AI programme for the Ministry of External Affairs (MEA) and SSIFS. The repository holds a working demo that records a meeting, transcribes it on the laptop with speaker labels, writes minutes with a local model, and files everything into a searchable knowledge base, with no audio or text leaving the machine. It also holds the programme documents and a guide to agentic AI tools for diplomatic work.

## What is in the repository
| Path | What it is |
|---|---|
| `MEA-AI-Second-Brain-—-Offline-Meeting-Transcription-Demo/` | The demo app. Start with `START_HERE.md`; full guide in its `README.md` |
| `Meeting_Recorder_Options/` | Earlier experiments comparing offline transcription set-ups, and the prompt used |
| `20260526_MEA_Agentic_Tools_Guide.md` (and `.txt`) | Guide to dictation, transcription and agentic tools, split into cloud tools for public work and offline tools for confidential work |
| `MEA_AI_Programme_v3.docx`, `MEA_AI_SecondBrain_Programme2.docx` | Programme outlines |
| `MEA_AI_SecondBrain_Brief.docx` | Brief on the second-brain demo |

## The demo in one paragraph
`mea_pipeline.py` ties together transcription (faster-whisper in `mea_transcribe.py`; WhisperX with pyannote speaker labels in `mea_diarize.py`), minutes and SOP generation through a local Ollama model (`mea_summarize.py`, default `qwen3:4b`), and a SQLite knowledge graph of people, commitments, topics and decisions (`mea_knowledge.py`). `mea_ui.py` serves a browser UI at `http://localhost:7860`; `mea_watch.py` watches a folder for new recordings; `mea_chat.py` lets you ask questions about a transcript; `mea_whatsapp.py` can send minutes through WhatsApp Desktop on macOS. `docs/RASPBERRY_PI_GUIDE.md` covers an air-gapped Raspberry Pi set-up.

## Run the demo
Requires macOS on Apple Silicon (or Linux), Python 3, and Ollama with `qwen3:4b` pulled.

```sh
cd "MEA-AI-Second-Brain-—-Offline-Meeting-Transcription-Demo"
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 mea_ui.py
```

On a Mac you can instead double-click `Launch MEA Brain.command`. Note that `START_HERE.md` gives a launch path under `~/Downloads/Claude Experiments/...` from the original machine; use the commands above from wherever you cloned the repository.

## Not in the repository
Audio files (`audio_in/`) and the generated `knowledge_graph.db` are excluded by `.gitignore`.
