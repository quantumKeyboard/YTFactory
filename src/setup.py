import os
import urllib.request
import urllib.error

def download_file(url, destination):
    print(f"Downloading {url} to {destination}...")
    try:
        # We use a simple urllib approach. For large files like SDXL, it's better if the user uses a browser.
        urllib.request.urlretrieve(url, destination)
        print(f"Successfully downloaded {destination}")
    except Exception as e:
        print(f"Error downloading {url}: {e}")

def main():
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    
    # 1. Download Piper Voice (en_US-lessac-medium)
    voice_onnx_url = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx?download=true"
    voice_json_url = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json?download=true"
    
    download_file(voice_onnx_url, os.path.join(assets_dir, "en_US-lessac-medium.onnx"))
    download_file(voice_json_url, os.path.join(assets_dir, "en_US-lessac-medium.onnx.json"))
    
    print("\n--- Setup Complete ---")
    print("For the SDXL model, it is a 6.5 GB file.")
    print("To ensure a stable download, please manually download it from:")
    print("https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors")
    print("And place it inside your ComfyUI 'models/checkpoints' folder.")

if __name__ == "__main__":
    main()
