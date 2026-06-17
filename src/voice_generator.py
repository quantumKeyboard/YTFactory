import subprocess
import os
import yaml

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)

def generate_voice(text: str, output_path: str):
    print(f"Generating voice for text: {text[:50]}...")
    
    # We use edge-tts for a high quality neural voice
    # Ensure the output ends with .mp3 or .wav as appropriate. If it's passed as .wav, edge-tts writes mp3 stream inside, but ffmpeg handles it fine. Let's just pass output_path directly.
    try:
        process = subprocess.Popen(
            ['edge-tts', '--voice', 'en-US-ChristopherNeural', '--text', text, '--write-media', output_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            print(f"Error running edge-tts: {stderr.decode('utf-8')}")
            return False
            
        return True
    except Exception as e:
        print(f"Error generating voice: {e}")
        return False

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "audio")
    os.makedirs(out_dir, exist_ok=True)
    generate_voice("This is a test of the edge TTS voice generation system.", os.path.join(out_dir, "test.mp3"))
