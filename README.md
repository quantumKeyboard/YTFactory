# Fully Automated YouTube Shorts Factory 🏭🎬

A production-ready Python application that fully automates the creation and scheduling of YouTube Shorts using entirely local, open-source AI models.

## 🚀 Features

- **Automated Ideation**: Generates unique topics based on your configured niches to ensure no duplicate content.
- **AI Scriptwriting**: Uses local LLMs (via Ollama) to write engaging, factually accurate 30-45 second scripts.
- **Premium Voiceover**: Utilizes `edge-tts` for highly natural, engaging neural text-to-speech.
- **Dynamic Subtitles**: Automatically generates word-by-word highlighted subtitles with dynamic pop animations using Faster-Whisper and ASS formats.
- **Smart Audio Ducking**: Seamlessly lowers background music volume when the narrator speaks.
- **YouTube Upload Integration**: Connects to the YouTube Data API to schedule and publish videos with auto-generated metadata and custom thumbnails.

---

## 🛠️ Installation & Setup

Follow these steps to get the project running locally.

### 1. Prerequisites
- **Python 3.10+** installed on your system.
- **FFmpeg** installed and added to your system's PATH. This is required for video and audio processing.
- **Ollama** installed on your system (Download from [ollama.com](https://ollama.com)).

### 2. Install Python Dependencies
Clone this repository and run the following command to install the required Python packages:
```bash
pip install -r requirements.txt
```

### 3. Setup Ollama
Make sure Ollama is running in the background. Pull the default language model (e.g., `qwen3.5` or `llama3`):
```bash
ollama run qwen3.5
```

### 4. YouTube API Credentials
If you plan to use the automated upload feature:
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project and enable the **YouTube Data API v3**.
3. Create OAuth 2.0 Client ID credentials.
4. Download the JSON file, rename it to `client_secret.json`, and place it in the `config/` directory.

---

## ⚙️ Configuration

Everything is modular and controlled via `config/settings.yaml`. 
You can modify the LLM model, the generation times, and toggle the upload feature on or off. Add new content categories to `config/niches.yaml`.

## 📚 Documentation
For a detailed breakdown of how to run the pipeline, check out the [GUIDE.md](./GUIDE.md) file.
