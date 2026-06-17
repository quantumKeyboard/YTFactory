# 🎬 YTFactory — Automated YouTube Shorts Factory

Fully automated pipeline that generates, narrates, edits, and uploads YouTube Shorts with zero manual effort after initial setup.

---

## ✨ What's New
- **Kokoro TTS** — High-quality local neural TTS replaces Microsoft edge-tts
- **Dual LLM paths** — Choose between local Ollama or Ollama Cloud before each run
- **One-command onboarding** — `python onboard.py` configures everything interactively

---

## 🚀 Quick Start

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Run onboarding (one time)
```bash
python onboard.py
```
This will:
- Install any missing packages
- Ask for your LLM model + Ollama Cloud API key (optional)
- Ask for your Pexels API key (free stock video)
- Let you pick a Kokoro voice and run a live TTS test
- Configure YouTube upload settings

### 3. Generate your first video
```bash
# Interactive LLM mode selection, then run once
python main.py --run-once --niche space_facts

# Skip the prompt with a flag
python main.py --run-once --niche space_facts --mode local
python main.py --run-once --niche space_facts --mode cloud
```

---

## 🤖 LLM Modes

Every time you start a run, you'll see:
```
═══════════════════════════════════════════════════════
  🤖  YTFactory — LLM Mode Selection
═══════════════════════════════════════════════════════
  [1] Local Ollama  (http://localhost:11434)
  [2] Ollama Cloud  (https://ollama.com/api — needs API key)
═══════════════════════════════════════════════════════
  Choose mode [1/2]:
```

| Mode | Requirement | Best for |
|------|-------------|----------|
| **Local** | `ollama serve` running, model pulled | Privacy, no cost |
| **Cloud** | `cloud_api_key` in `settings.yaml` | Speed, no GPU needed |

Skip the prompt with `--mode local` or `--mode cloud`.

---

## 🎙️ Voice (Kokoro TTS)

Kokoro is an open-weight neural TTS model running 100% locally.

| Voice | Style |
|-------|-------|
| `af_heart` | Warm American female (default) |
| `af_bella` | Expressive American female |
| `bm_lewis` | Natural British male |
| `bm_daniel` | Deep British male |
| `am_adam` | Energetic American male |

Change voice in `config/settings.yaml` under `voice.kokoro_voice`.

---

## 🖥️ Commands

```bash
# One-time setup
python onboard.py

# Generate 1 video (no upload)
python main.py --run-once --niche space_facts

# Generate a batch of 5 for manual review
python main.py --batch 5 --niche space_facts

# Pre-populate topic queue
python main.py --generate-topics space_facts

# Start the scheduled daemon (3 videos/day)
python main.py

# Force a specific LLM mode (non-interactive)
python main.py --run-once --mode cloud
```

---

## 📁 Pipeline Steps

```
Topic (SQLite) → Script (LLM) → Voice (Kokoro) → Subtitles (Whisper)
→ Media (Pexels) → Video (FFmpeg) → Metadata (LLM) → Thumbnail (Pillow) → Upload (YouTube API)
```

---

## ⚙️ Configuration

All settings live in `config/settings.yaml`. Run `python onboard.py` to edit them interactively, or modify directly:

```yaml
llm:
  model: "qwen3.5:latest"
  local_url: "http://localhost:11434"
  cloud_url:  "https://ollama.com/api"
  cloud_api_key: "your-key-here"

voice:
  kokoro_voice: "af_heart"
  speed: 1.0
```
