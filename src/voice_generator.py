import os
import yaml
import numpy as np

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)

def generate_voice(text: str, output_path: str) -> bool:
    """
    Generate speech from text using Kokoro TTS and save it as a WAV file.
    Kokoro yields audio chunks; we concatenate them into one file.
    """
    print(f"[Kokoro TTS] Generating voice for: {text[:60]}...")
    try:
        import soundfile as sf
        from kokoro import KPipeline

        settings = load_config()
        voice_cfg = settings.get('voice', {})
        voice_name = voice_cfg.get('kokoro_voice', 'af_heart')
        speed      = float(voice_cfg.get('speed', 1.0))
        lang_code  = voice_cfg.get('kokoro_lang', 'a')   # 'a' = American English
        sample_rate = 24000  # Kokoro always outputs 24 kHz

        pipeline = KPipeline(lang_code=lang_code)

        audio_chunks = []
        generator = pipeline(text, voice=voice_name, speed=speed)
        for _gs, _ps, audio in generator:
            if audio is not None and len(audio) > 0:
                audio_chunks.append(audio)

        if not audio_chunks:
            print("[Kokoro TTS] ERROR: no audio chunks produced.")
            return False

        full_audio = np.concatenate(audio_chunks, axis=0)

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Force .wav extension so FFmpeg is happy
        wav_path = os.path.splitext(output_path)[0] + ".wav"
        sf.write(wav_path, full_audio, sample_rate)

        # If the caller requested a different path (e.g. .mp3), rename so the
        # pipeline can still find the file it originally asked for.
        if wav_path != output_path:
            import shutil
            shutil.move(wav_path, output_path)

        print(f"[Kokoro TTS] Saved audio → {output_path}")
        return True

    except ImportError as e:
        print(f"[Kokoro TTS] Import error: {e}")
        print("  Run:  pip install kokoro soundfile")
        return False
    except Exception as e:
        print(f"[Kokoro TTS] Error: {e}")
        return False


if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "audio")
    os.makedirs(out_dir, exist_ok=True)
    ok = generate_voice(
        "Hello! This is a test of the Kokoro TTS voice generation system.",
        os.path.join(out_dir, "test_kokoro.wav")
    )
    print("Success!" if ok else "Failed.")
