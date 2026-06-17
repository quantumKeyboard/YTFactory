import os
import shutil
import logging
import datetime
import yaml

from .database import (
    get_unused_topic, mark_topic_used, save_video_metadata,
    update_video_status, get_connection
)
from .topic_generator import generate_topics
from .script_generator import generate_script
from .media_fetcher import fetch_from_pexels
from .voice_generator import generate_voice
from .subtitle_generator import generate_subtitles
from .video_builder import build_video
from .thumbnail_generator import generate_thumbnail
from .metadata_generator import generate_metadata
from .uploader import upload_video, upload_thumbnail

logger = logging.getLogger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)

def _mark_topic_failed(topic_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE topics SET used = 1 WHERE id = ?", (topic_id,))
    conn.commit()
    conn.close()

def _cleanup_files(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception:
            pass

def run_pipeline(upload: bool = None, schedule_time: str = None, niche: str = None, topic: str = None):
    settings = load_config()
    if upload is None:
        upload = settings['scheduler']['upload_enabled']
    
    logger.info("--- Starting YouTube Shorts Generation Pipeline ---")
    print("--- Starting YouTube Shorts Generation Pipeline ---")

    from .llm_helper import load_niches
    import random
    import re

    out_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    topic_id = None
    topic_title = None
    audio_path = None
    ass_path = None
    video_path = None
    thumbnail_path = None
    metadata_txt_path = None
    scene_media_paths = []

    # ── STEP 1: Topic ─────────────────────────────────────────────────────────
    if topic:
        # Direct mode: topic string provided — skip DB queue entirely
        topic_title = topic.strip()
        topic_id    = None  # no DB row
        if not niche:
            niche = "direct"
        print(f"\n✓ Topic (direct): {topic_title}")
    else:
        # Queue mode: pick from SQLite topic pool
        if not niche:
            niches = load_niches()
            niche = random.choice(niches)['id']
            print(f"Randomly selected niche: {niche}")
        try:
            topic_record = get_unused_topic(niche)
            if not topic_record:
                print(f"No unused topics for niche '{niche}'. Generating more...")
                generate_topics(niche, 5)
                topic_record = get_unused_topic(niche)
            if not topic_record:
                print("ERROR: Could not get any topic after generation attempt.")
                return False
            topic_id    = topic_record['id']
            topic_title = topic_record['title']
            print(f"\n✓ Topic selected: {topic_title}")
        except Exception as e:
            logger.error(f"Topic step failed: {e}")
            print(f"ERROR in topic step: {e}")
            return False

    # Build a safe filename slug from the topic title
    slug = re.sub(r'[^\w]+', '_', topic_title.lower())[:50]
    base_name = f"video_{slug}" if topic_id is None else f"video_{topic_id}"
    audio_path        = os.path.join(out_dir, "output", "audio",      f"{base_name}.wav")
    ass_path       = os.path.join(out_dir, "output", "subtitles", f"{base_name}.ass")
    video_path     = os.path.join(out_dir, "output", "videos",    f"{base_name}.mp4")
    thumbnail_path = os.path.join(out_dir, "output", "thumbnails",f"{base_name}.png")
    metadata_txt_path = os.path.join(out_dir, "output", "metadata", f"{base_name}.txt")

    # Ensure output dirs exist
    os.makedirs(os.path.dirname(audio_path), exist_ok=True)
    os.makedirs(os.path.dirname(ass_path), exist_ok=True)
    os.makedirs(os.path.dirname(video_path), exist_ok=True)
    os.makedirs(os.path.dirname(thumbnail_path), exist_ok=True)
    os.makedirs(os.path.dirname(metadata_txt_path), exist_ok=True)

    # ── STEP 2: Script ────────────────────────────────────────────────────────
    try:
        script = generate_script(topic_title)
        if not script or not script.get('scenes'):
            raise ValueError("Script generation returned empty result.")
        print(f"✓ Script generated ({len(script['scenes'])} scenes)")
    except Exception as e:
        logger.error(f"Script step failed: {e}")
        print(f"ERROR in script step: {e}")
        _mark_topic_failed(topic_id)
        return False

    # ── STEP 3: Voice ─────────────────────────────────────────────────────────
    try:
        # Ensure every scene ends with punctuation so Piper knows to pause naturally
        cleaned_narrations = []
        for scene in script['scenes']:
            text = scene['narration'].strip()
            if not text.endswith(('.', '!', '?')):
                text += '.'
            cleaned_narrations.append(text)
            
        full_narration = " ".join(cleaned_narrations)
        if not generate_voice(full_narration, audio_path):
            raise RuntimeError("Kokoro TTS returned failure.")
        print(f"✓ Voice generated: {audio_path}")
    except Exception as e:
        logger.error(f"Voice step failed: {e}")
        print(f"ERROR in voice step: {e}")
        _mark_topic_failed(topic_id)
        _cleanup_files(audio_path)
        return False

    # ── STEP 4: Subtitles ─────────────────────────────────────────────────────
    try:
        if not generate_subtitles(audio_path, ass_path):
            raise RuntimeError("Subtitle generation returned failure.")
        print(f"✓ Subtitles generated: {ass_path}")
    except Exception as e:
        logger.error(f"Subtitle step failed: {e}")
        print(f"ERROR in subtitle step: {e}")
        _mark_topic_failed(topic_id)
        _cleanup_files(audio_path, ass_path)
        return False

    # ── STEP 5: Media Fetch ───────────────────────────────────────────────────
    try:
        scenes_data = []
        for i, scene in enumerate(script['scenes']):
            keyword = scene.get('search_keyword', topic_title)
            ext_hint = "mp4"
            media_path = os.path.join(out_dir, "output", "videos", f"{base_name}_scene_{i}.{ext_hint}")
            
            success = fetch_from_pexels(keyword, niche, media_path)
            if not success:
                # Final fallback: use the generic colour plate we generated during setup
                fallback_src = os.path.join(out_dir, "assets", "fallbacks", "generic", "fallback1.jpg")
                if os.path.exists(fallback_src):
                    shutil.copy(fallback_src, media_path.replace('.mp4', '.jpg'))
                    media_path = media_path.replace('.mp4', '.jpg')
                else:
                    raise RuntimeError(f"No media available for scene {i}")
            
            scene_media_paths.append(media_path)
            scenes_data.append({"image_path": media_path, "duration": scene['duration']})
            print(f"  ✓ Scene {i+1}/{len(script['scenes'])}: '{keyword}'")

        print(f"✓ All scene media fetched ({len(scenes_data)} scenes)")
    except Exception as e:
        logger.error(f"Media fetch step failed: {e}")
        print(f"ERROR in media fetch step: {e}")
        _mark_topic_failed(topic_id)
        _cleanup_files(audio_path, ass_path, *scene_media_paths)
        return False

    # ── STEP 6: Video Assembly ────────────────────────────────────────────────
    try:
        if not build_video(scenes_data, audio_path, ass_path, video_path):
            raise RuntimeError("FFmpeg video build returned failure.")
        print(f"✓ Video assembled: {video_path}")
    except Exception as e:
        logger.error(f"Video build step failed: {e}")
        print(f"ERROR in video build step: {e}")
        _mark_topic_failed(topic_id)
        _cleanup_files(audio_path, ass_path, video_path, *scene_media_paths)
        return False

    # ── STEP 7: Metadata ──────────────────────────────────────────────────────
    try:
        metadata = generate_metadata(topic_title, script.get('description', ''))
        if not metadata:
            raise ValueError("Metadata generation returned None.")
        print(f"✓ Metadata generated: \"{metadata['title']}\"")
    except Exception as e:
        logger.warning(f"Metadata step failed (non-fatal): {e}")
        print(f"WARNING in metadata step (using fallback): {e}")
        metadata = {
            "title": script.get('title', topic_title)[:60],
            "description": script.get('description', ''),
            "tags": script.get('tags', []),
            "hashtags": ["#shorts", "#facts"]
        }
        
    # Save metadata locally to txt file
    try:
        with open(metadata_txt_path, 'w', encoding='utf-8') as f:
            f.write(f"TITLE:\n{metadata['title']}\n\n")
            f.write(f"DESCRIPTION:\n{metadata['description']}\n\n")
            f.write(f"TAGS: {', '.join(metadata.get('tags', []))}\n")
            f.write(f"HASHTAGS: {' '.join(metadata.get('hashtags', []))}\n")
        print(f"✓ Metadata saved locally: {metadata_txt_path}")
    except Exception as e:
        print(f"Warning: could not write local metadata file: {e}")

    # ── STEP 8: Thumbnail ─────────────────────────────────────────────────────
    try:
        first_media = scenes_data[0]['image_path'] if scenes_data else None
        if first_media:
            generate_thumbnail(metadata['title'], first_media, thumbnail_path)
            print(f"✓ Thumbnail generated: {thumbnail_path}")
    except Exception as e:
        logger.warning(f"Thumbnail step failed (non-fatal): {e}")
        print(f"WARNING in thumbnail step: {e}")
        thumbnail_path = None  # Pipeline continues without thumbnail

    # ── Save to DB ────────────────────────────────────────────────────────────
    tags = metadata.get('tags', []) + metadata.get('hashtags', [])
    video_db_id = save_video_metadata(
        topic_id, metadata['title'], metadata['description'],
        tags, video_path, thumbnail_path or ""
    )
    if topic_id is not None:
        mark_topic_used(topic_id)
    print(f"\n✓ Video #{video_db_id} saved to database. Status: ready")

    # ── STEP 9: Upload (Optional) ─────────────────────────────────────────────
    if upload:
        try:
            publish_at_iso = None
            if schedule_time:
                h, m = map(int, schedule_time.split(':'))
                now = datetime.datetime.utcnow()
                publish_date = now.replace(hour=h, minute=m, second=0, microsecond=0)
                if publish_date < now:
                    publish_date += datetime.timedelta(days=1)
                publish_at_iso = publish_date.strftime('%Y-%m-%dT%H:%M:%S') + 'Z'

            yt_id = upload_video(
                video_path, metadata['title'], metadata['description'],
                tags, privacy_status="private", publish_at=publish_at_iso
            )
            if yt_id and thumbnail_path and os.path.exists(thumbnail_path):
                upload_thumbnail(yt_id, thumbnail_path)
            update_video_status(video_db_id, "uploaded")
            print(f"✓ Uploaded to YouTube: https://youtube.com/watch?v={yt_id}")
        except Exception as e:
            logger.error(f"Upload step failed: {e}")
            print(f"ERROR in upload step: {e}")
            update_video_status(video_db_id, "upload_failed")

    print("\n--- Pipeline complete! ---")
    return True


if __name__ == "__main__":
    run_pipeline()
