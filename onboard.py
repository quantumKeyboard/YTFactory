#!/usr/bin/env python3
"""
onboard.py — YTFactory First-Run Setup
Run this once to configure all your API keys and install dependencies.
Usage:  python onboard.py
"""

import subprocess
import sys
import os
import yaml

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "settings.yaml")


# ── Helpers ────────────────────────────────────────────────────────────────────

def banner(text: str):
    w = 60
    print("\n" + "═" * w)
    print(f"  {text}")
    print("═" * w)


def ask(prompt: str, default: str = "", secret: bool = False) -> str:
    if default:
        display_default = "***" if secret else default
        hint = f" [{display_default}]"
    else:
        hint = ""
    try:
        if secret:
            import getpass
            value = getpass.getpass(f"  {prompt}{hint}: ").strip()
        else:
            value = input(f"  {prompt}{hint}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        value = ""
    return value or default


def pip_install(*packages: str):
    cmd = [sys.executable, "-m", "pip", "install", "--quiet", *packages]
    print(f"  Installing: {' '.join(packages)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ✗ pip error:\n{result.stderr[:500]}")
    else:
        print(f"  ✓ Done")


def load_settings() -> dict:
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)


def save_settings(cfg: dict):
    with open(CONFIG_PATH, 'w') as f:
        yaml.dump(cfg, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


# ── Steps ──────────────────────────────────────────────────────────────────────

def step_dependencies():
    banner("Step 1 — Installing / Verifying Dependencies")
    packages = {
        "kokoro":                    "kokoro",
        "soundfile":                 "soundfile",
        "numpy":                     "numpy",
        "faster_whisper":            "faster-whisper>=1.0.2",
        "requests":                  "requests>=2.32.3",
        "yaml":                      "pyyaml>=6.0.1",
        "PIL":                       "pillow>=10.3.0",
        "apscheduler":               "apscheduler>=3.10.4",
        "google.auth":               "google-auth-oauthlib>=1.2.0",
    }

    missing = []
    for module, pkg in packages.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"\n  Missing packages: {', '.join(missing)}")
        pip_install(*missing)
    else:
        print("  ✓ All Python dependencies already installed.")

    # Check edge-tts is gone / not relied upon
    try:
        import importlib
        importlib.import_module("edge_tts")
        print("  ℹ  edge-tts is still installed (unused). You may uninstall it with:")
        print("     pip uninstall edge-tts -y")
    except ImportError:
        pass


def step_llm():
    banner("Step 2 — LLM Configuration")
    cfg = load_settings()

    print("""
  YTFactory can use either:
    [1] Local Ollama  — free, private, runs on your machine
    [2] Ollama Cloud  — fast cloud inference (API key required)

  You can switch between them at any time when starting a run.
""")

    # Model
    current_model = cfg['llm'].get('model', 'qwen3.5:latest')
    model = ask("Ollama model name", default=current_model)
    cfg['llm']['model'] = model

    # Cloud API key
    current_key = cfg['llm'].get('cloud_api_key', '')
    print("\n  Ollama Cloud API key (leave blank to skip / use local only):")
    print("  Get yours at: https://ollama.com/settings/keys")
    cloud_key = ask("Cloud API key", default=current_key, secret=True)
    if cloud_key:
        cfg['llm']['cloud_api_key'] = cloud_key
        print("  ✓ Cloud API key saved.")
    else:
        cfg['llm']['cloud_api_key'] = ""
        print("  ↷ Skipped — local mode only.")

    save_settings(cfg)


def step_pexels():
    banner("Step 3 — Pexels API Key (free stock video)")
    cfg = load_settings()

    current_key = cfg.get('pexels', {}).get('api_key', '')
    print("\n  Get a free key at: https://www.pexels.com/api/")
    key = ask("Pexels API key", default=current_key, secret=True)
    if key:
        cfg['pexels']['api_key'] = key
        save_settings(cfg)
        print("  ✓ Pexels key saved.")
    else:
        print("  ✗ No Pexels key — media fetch step will use fallback images.")


def step_voice():
    banner("Step 4 — Kokoro TTS Voice Selection")
    cfg = load_settings()

    print("""
  Available Kokoro voices (recommended):
    af_heart   — warm American female (default)
    af_bella   — expressive American female
    af_sarah   — calm American female
    bm_lewis   — natural British male
    bm_daniel  — deep British male
    am_adam    — energetic American male

  Full list: https://huggingface.co/hexgrad/Kokoro-82M
""")

    current_voice = cfg.get('voice', {}).get('kokoro_voice', 'af_heart')
    voice = ask("Voice name", default=current_voice)
    cfg['voice']['kokoro_voice'] = voice

    current_speed = str(cfg.get('voice', {}).get('speed', 1.0))
    speed_str = ask("Speed (0.5–2.0, 1.0 = normal)", default=current_speed)
    try:
        cfg['voice']['speed'] = float(speed_str)
    except ValueError:
        cfg['voice']['speed'] = 1.0

    save_settings(cfg)
    print(f"  ✓ Voice: {voice} @ {cfg['voice']['speed']}x speed")


def step_youtube():
    banner("Step 5 — YouTube Upload (Optional)")
    cfg = load_settings()

    print("""
  YouTube upload uses OAuth2 (client_secrets.json).
  If you don't have one yet:
    1. Go to https://console.cloud.google.com/
    2. Create a project → Enable YouTube Data API v3
    3. Create OAuth credentials → Download as client_secrets.json
    4. Place client_secrets.json in the project root folder.

  Upload is currently: {}
""".format("ENABLED" if cfg['scheduler']['upload_enabled'] else "DISABLED (safe default)"))

    enable = ask("Enable auto-upload to YouTube? [y/N]", default="n").lower()
    cfg['scheduler']['upload_enabled'] = enable == 'y'
    save_settings(cfg)

    if cfg['scheduler']['upload_enabled']:
        if not os.path.exists(os.path.join(os.path.dirname(__file__), "client_secrets.json")):
            print("  ⚠  client_secrets.json NOT found in project root — upload will fail.")
            print("     Download it from Google Cloud Console and place it here.")
        else:
            print("  ✓ client_secrets.json found.")
    else:
        print("  ✓ Auto-upload remains disabled. Run with --run-once to generate + review.")


def step_verify_kokoro():
    banner("Step 6 — Verify Kokoro TTS")
    print("\n  Running a quick TTS synthesis test...")
    try:
        import soundfile as sf
        from kokoro import KPipeline
        import numpy as np

        cfg = load_settings()
        voice_name = cfg.get('voice', {}).get('kokoro_voice', 'af_heart')
        lang_code  = cfg.get('voice', {}).get('kokoro_lang', 'a')

        pipeline = KPipeline(lang_code=lang_code)
        test_text = "YTFactory is ready. Let's make some videos."
        chunks = []
        for _gs, _ps, audio in pipeline(test_text, voice=voice_name):
            if audio is not None:
                chunks.append(audio)

        if chunks:
            out_path = os.path.join(os.path.dirname(__file__), "output", "audio", "onboard_test.wav")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            sf.write(out_path, np.concatenate(chunks), 24000)
            print(f"  ✓ Kokoro TTS working! Test audio saved to:\n    {out_path}")
        else:
            print("  ✗ Kokoro produced no audio — check your installation.")
    except ImportError:
        print("  ✗ Kokoro not installed. Run: pip install kokoro soundfile")
    except Exception as e:
        print(f"  ✗ Kokoro test failed: {e}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n" + "█" * 60)
    print("█" + " " * 20 + "YTFactory Onboarding" + " " * 18 + "█")
    print("█" + " " * 15 + "Automated Short-Form Video Factory" + " " * 8 + "█")
    print("█" * 60)
    print("\nThis wizard will install dependencies and configure all keys.")
    print("Your settings are saved to:  config/settings.yaml\n")

    input("  Press ENTER to begin (Ctrl+C to exit)...")

    step_dependencies()
    step_llm()
    step_pexels()
    step_voice()
    step_youtube()
    step_verify_kokoro()

    banner("✅  Onboarding Complete!")
    print("""
  You're ready to generate videos. Common commands:

  Generate 1 video (no upload):
    python main.py --run-once --niche space_facts

  Generate a batch of 5 for review:
    python main.py --batch 5 --niche space_facts

  Pre-generate topics:
    python main.py --generate-topics space_facts

  Start scheduled daemon:
    python main.py

  Re-run this setup anytime:
    python onboard.py
""")


if __name__ == "__main__":
    main()
