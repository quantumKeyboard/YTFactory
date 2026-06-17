# YouTube Shorts Factory: User Guide 📖

An automated, local-first pipeline for generating, rendering, and uploading YouTube Shorts.

## 🧠 How It Works
The pipeline uses a sequence of automated steps to produce short-form videos:

1. **Topic Generation (`src/topic_generator.py`)**: Uses a local LLM via Ollama to come up with catchy, factual, and interesting video topics based on niches defined in `config/niches.yaml`. It ensures no duplicates are used by storing history in `database.sqlite`.
2. **Script Generation (`src/script_generator.py`)**: Uses the LLM to write a 30-45 second script broken down into 4-6 scenes. Each scene has a specific duration and a stock video search keyword.
3. **Voice Generation (`src/voice_generator.py`)**: Uses `edge-tts` to convert the script into a natural-sounding, engaging voiceover.
4. **Subtitle Generation (`src/subtitle_generator.py`)**: Uses Faster-Whisper to transcribe the voiceover and generate word-level animated `.ass` subtitles with dynamic pop-in effects.
5. **Media Fetching (`src/media_fetcher.py`)**: Fetches relevant background videos from Pexels using the search keywords. If Pexels fails or limits are reached, it falls back to local assets in `assets/fallbacks/`.
6. **Video Assembly (`src/video_builder.py`)**: Uses FFmpeg to compile the stock footage, apply Ken Burns zooms (for images), overlay the audio, burn the subtitles, and apply smart background music ducking.
7. **Metadata Generation (`src/metadata_generator.py`)**: Generates an SEO-optimized title (with hashtags embedded), description, and tags for the video.
8. **Thumbnail Generation (`src/thumbnail_generator.py`)**: Extracts a frame from the first scene and overlays bold, high-CTR text using Pillow.
9. **Uploading (`src/uploader.py`)**: Authenticates with the YouTube API and uploads the final video, thumbnail, and metadata.

---

## 🚀 How to Run the Project

### 1. The Single Run & Upload Script (Recommended for Testing)
To generate exactly **one** video and automatically upload it:
```bash
python run_single_upload.py
```
*Note: This requires your YouTube API credentials (`client_secret.json`) to be placed in the `config/` directory. If it's your first time, a browser window will open to authenticate.*

### 2. The Batch Generator (Without Uploading)
If you want to generate multiple videos locally without uploading them immediately:
```bash
python main.py --batch 3
```
This will generate 3 videos and save them in the `output/videos/` folder.

### 3. Generate for a Specific Niche
By default, the pipeline picks a random niche from `config/niches.yaml`. You can force a specific niche:
```bash
python main.py --batch 1 --niche space_facts
```

### 4. The Automated Scheduler
To run the factory continuously on a schedule:
```bash
python main.py
```
This will start the scheduler defined in `config/settings.yaml`. It will generate and upload videos automatically at regular intervals.

---

## 📁 Folder Structure
- `assets/`: Contains fallback media, fonts, and background music.
- `config/`: Configuration files (`settings.yaml`, `niches.yaml`, and YouTube credentials).
- `output/`: All generated artifacts are saved here (`audio/`, `subtitles/`, `videos/`, `thumbnails/`, and `metadata/`).
- `src/`: The core python modules for each step of the pipeline.
- `database.sqlite`: A local SQLite database that tracks used topics, generated videos, and media cache to prevent repetition.
