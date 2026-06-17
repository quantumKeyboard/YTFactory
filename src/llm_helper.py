"""
llm_helper.py — LLM gateway supporting both local Ollama and Ollama Cloud.

API FORMAT DIFFERENCE (this was the root cause of the 403):
  Local  → POST /api/generate      (Ollama native, streaming NDJSON)
  Cloud  → POST /v1/chat/completions (OpenAI-compatible, SSE streaming)

LLM mode is resolved once per session:
  1. If env-var YTFACTORY_LLM_MODE is set to 'local' or 'cloud', that is used.
  2. Otherwise the user is asked interactively at startup (cached for the whole run).
"""

import requests
import json
import yaml
import os
import sys
import re

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")
NICHES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "niches.yaml")

# ── Session-level LLM mode cache ──────────────────────────────────────────────
_llm_mode: str | None = None


def get_llm_mode() -> str:
    """Return 'local' or 'cloud'. Prompts the user once per session if not set."""
    global _llm_mode

    if _llm_mode is not None:
        return _llm_mode

    env_mode = os.environ.get("YTFACTORY_LLM_MODE", "").strip().lower()
    if env_mode in ("local", "cloud"):
        _llm_mode = env_mode
        print(f"\n[LLM] Mode from environment: {_llm_mode.upper()}")
        return _llm_mode

    print("\n" + "═" * 55)
    print("  🤖  YTFactory — LLM Mode Selection")
    print("═" * 55)
    print("  [1] Local Ollama  (http://localhost:11434)")
    print("  [2] Ollama Cloud  (https://ollama.com — needs API key)")
    print("═" * 55)

    while True:
        choice = input("  Choose mode [1/2]: ").strip()
        if choice == "1":
            _llm_mode = "local"
            break
        elif choice == "2":
            _llm_mode = "cloud"
            break
        else:
            print("  Invalid choice. Enter 1 or 2.")

    print(f"  ✓ Using: {_llm_mode.upper()} mode\n")
    return _llm_mode


def set_llm_mode(mode: str):
    """Allow external code (e.g. onboarding) to pre-set the mode."""
    global _llm_mode
    assert mode in ("local", "cloud"), "mode must be 'local' or 'cloud'"
    _llm_mode = mode


# ── Config helpers ─────────────────────────────────────────────────────────────

def load_config() -> dict:
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)


def load_niches() -> list:
    with open(NICHES_PATH, 'r') as f:
        return yaml.safe_load(f)['niches']


# ── Response cleaning ──────────────────────────────────────────────────────────

def _clean_response(text: str) -> str:
    """Strip <think>…</think> blocks that qwen3.5 emits, then clean markdown fences."""
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL).strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


# ── Core generation ────────────────────────────────────────────────────────────

def generate_with_streaming(prompt: str, prefix: str = "") -> str:
    """Main entry point for all LLM calls. Routes to local or cloud backend."""
    settings = load_config()
    mode     = get_llm_mode()

    llm_cfg = settings['llm']
    timeout = llm_cfg.get('timeout_seconds', 120)
    model   = None  # resolved per-mode below

    if mode == "local":
        base_url = llm_cfg.get('local_url', 'http://localhost:11434').rstrip('/')
        api_key  = None
        # Use local_model if set, otherwise fall back to generic 'model'
        model = llm_cfg.get('local_model', llm_cfg.get('model', 'qwen3.5:latest'))
    else:
        base_url = llm_cfg.get('cloud_url', 'https://ollama.com').rstrip('/')
        # Normalize: strip any /api or /v1 suffix — we build the path ourselves
        for suffix in ('/api', '/v1'):
            if base_url.endswith(suffix):
                base_url = base_url[:-len(suffix)]
        api_key = llm_cfg.get('cloud_api_key', '').strip() or None
        if not api_key:
            print("[LLM] WARNING: cloud mode selected but cloud_api_key is empty in settings.yaml")
        # Use cloud_model if set, otherwise fall back to generic 'model'
        model = llm_cfg.get('cloud_model', llm_cfg.get('model', 'gpt-oss:20b-cloud'))

    # Qwen3 no-think shortcut (local only; cloud models ignore it gracefully)
    full_prompt = prompt + "\n/no_think"

    response_text = _attempt_generation(full_prompt, prefix, model, mode, base_url, api_key, timeout)

    if response_text:
        response_text = _clean_response(response_text)

    # Fallback model retry
    if not response_text:
        fallback = llm_cfg.get('fallback_model', '').strip()
        if fallback and fallback != model:
            print(f"\n[LLM] Retrying with fallback model: {fallback}...")
            response_text = _attempt_generation(
                full_prompt + "\nKeep it simple.", prefix + " (Retry)",
                fallback, mode, base_url, api_key, timeout
            )
            if response_text:
                response_text = _clean_response(response_text)

    return response_text


def _attempt_generation(
    prompt: str,
    prefix: str,
    model: str,
    mode: str,
    base_url: str,
    api_key: str | None,
    timeout: int,
) -> str:
    """
    Local  → Ollama native  POST /api/generate   (streaming NDJSON)
    Cloud  → OpenAI-compat  POST /v1/chat/completions (SSE streaming)
    """
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    print(f"\n{prefix}", flush=True)

    if mode == "local":
        return _call_ollama_native(prompt, model, base_url, headers, timeout)
    else:
        return _call_openai_compat(prompt, model, base_url, headers, timeout)


# ── Local: Ollama native /api/generate ────────────────────────────────────────

def _call_ollama_native(
    prompt: str, model: str, base_url: str,
    headers: dict, timeout: int,
) -> str:
    url = f"{base_url}/api/generate"
    payload = {"model": model, "prompt": prompt, "stream": True, "think": False}

    try:
        resp = requests.post(url, json=payload, headers=headers, stream=True, timeout=timeout)
        resp.raise_for_status()

        full_response = ""
        in_think = False
        for line in resp.iter_lines():
            if line:
                chunk = json.loads(line)
                word = chunk.get("response", "")
                if "<think>" in word:
                    in_think = True
                if "</think>" in word:
                    in_think = False
                    continue
                if not in_think:
                    full_response += word
                    print(word, end="", flush=True)

        print()
        return full_response.strip()

    except requests.exceptions.ConnectionError:
        print(f"\n[LLM] Connection refused — is Ollama running? Try: ollama serve")
        return ""
    except requests.exceptions.HTTPError as e:
        status = _status_from_exc(e)
        _print_http_error(status, model, url)
        return ""
    except requests.exceptions.Timeout:
        print(f"\n[LLM] Timed out after {timeout}s.")
        return ""
    except Exception as e:
        print(f"\n[LLM] Unexpected error: {e}")
        return ""


# ── Cloud: OpenAI-compatible /v1/chat/completions ─────────────────────────────

def _call_openai_compat(
    prompt: str, model: str, base_url: str,
    headers: dict, timeout: int,
) -> str:
    """
    Ollama Cloud exposes an OpenAI-compatible endpoint.
    Streaming response lines are SSE: 'data: {...}' or 'data: [DONE]'
    Delta content is in: choices[0].delta.content
    """
    url = f"{base_url}/v1/chat/completions"
    payload = {
        "model":    model,
        "messages": [{"role": "user", "content": prompt}],
        "stream":   True,
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, stream=True, timeout=timeout)
        resp.raise_for_status()

        full_response = ""
        for line in resp.iter_lines():
            if not line:
                continue
            # SSE lines are prefixed with "data: "
            raw = line.decode("utf-8") if isinstance(line, bytes) else line
            if not raw.startswith("data:"):
                continue
            data_str = raw[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
                delta = chunk.get("choices", [{}])[0].get("delta", {})
                word  = delta.get("content", "") or ""
                if word:
                    full_response += word
                    print(word, end="", flush=True)
            except json.JSONDecodeError:
                continue  # skip malformed chunks

        print()
        return full_response.strip()

    except requests.exceptions.ConnectionError:
        print(f"\n[LLM] Cloud connection error — check your internet and cloud_url in settings.yaml")
        return ""
    except requests.exceptions.HTTPError as e:
        status = _status_from_exc(e)
        _print_http_error(status, model, url)
        return ""
    except requests.exceptions.Timeout:
        print(f"\n[LLM] Cloud request timed out after {timeout}s. Try increasing timeout_seconds in settings.yaml")
        return ""
    except Exception as e:
        print(f"\n[LLM] Unexpected error: {e}")
        return ""


# ── Shared error helpers ───────────────────────────────────────────────────────

def _status_from_exc(e: requests.exceptions.HTTPError) -> int | str:
    if e.response is not None:
        return e.response.status_code
    m = re.search(r'(\d{3})', str(e))
    return int(m.group(1)) if m else "?"


def _print_http_error(status: int | str, model: str, url: str):
    if status == 401:
        print(f"\n[LLM] 401 Unauthorized — check your cloud_api_key in settings.yaml")
        print(f"       Get a key at: https://ollama.com/settings/keys")
    elif status == 403:
        print(f"\n[LLM] 403 Forbidden — your API key may not have access to model '{model}'")
        print(f"       • Verify the key at: https://ollama.com/settings/keys")
        print(f"       • Ensure you have an active Ollama Cloud subscription")
        print(f"       • Check the model name is available on cloud (not just locally)")
    elif status == 404:
        print(f"\n[LLM] 404 Not Found — model '{model}' may not be available")
        print(f"       For local: run 'ollama pull {model}'")
        print(f"       URL attempted: {url}")
    else:
        print(f"\n[LLM] HTTP {status} error at {url}")
