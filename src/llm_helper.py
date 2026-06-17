import requests
import json
import yaml
import os
import sys
import re

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")
NICHES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "niches.yaml")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)

def load_niches():
    with open(NICHES_PATH, 'r') as f:
        return yaml.safe_load(f)['niches']

def _clean_response(text: str) -> str:
    """Strip <think>...</think> blocks that qwen3.5 emits, then clean markdown fences."""
    # Remove thinking block (may span multiple lines)
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL).strip()

    # Strip markdown code fences
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]

    return text.strip()

def generate_with_streaming(prompt: str, prefix: str = "") -> str:
    settings = load_config()
    model = settings['llm']['model']
    timeout = settings['llm'].get('timeout_seconds', 120)

    # Append /no_think so Qwen3.5 skips the <think> block entirely (faster)
    full_prompt = prompt + "\n/no_think"
    
    response_text = _attempt_generation(full_prompt, prefix, model, timeout)
    
    # If model still returned something in a think block, strip it
    if response_text:
        response_text = _clean_response(response_text)
    
    # Retry with fallback model if configured and still empty
    if not response_text:
        fallback = settings['llm'].get('fallback_model', '').strip()
        if fallback and fallback != model:
            print(f"\nRetrying with fallback model: {fallback}...")
            response_text = _attempt_generation(full_prompt + "\nKeep it simple.", prefix + " (Retry)", fallback, timeout)
            if response_text:
                response_text = _clean_response(response_text)
            
    return response_text

def _attempt_generation(prompt: str, prefix: str, model: str, timeout: int) -> str:
    settings = load_config()
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "think": False  # Ollama API flag to disable thinking mode where supported
    }
    
    full_response = ""
    print(f"\n{prefix}", flush=True)
    
    try:
        response = requests.post(f"{settings['llm']['url']}/api/generate", json=payload, stream=True, timeout=timeout)
        response.raise_for_status()
        
        in_think = False
        for line in response.iter_lines():
            if line:
                chunk = json.loads(line)
                word = chunk.get("response", "")
                # Track think blocks to suppress console noise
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
        
    except requests.exceptions.Timeout:
        print(f"\nOllama timed out after {timeout}s.")
        return ""
    except Exception as e:
        print(f"\nOllama error: {e}")
        return ""
