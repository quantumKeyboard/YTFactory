import requests
import os
import random
from .llm_helper import load_config
from .database import get_connection

def mark_pexels_media_used(niche, keyword, pexels_id, media_path):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO media_cache (niche, keyword, pexels_id, media_path, used_count)
        VALUES (?, ?, ?, ?, 1)
        ON CONFLICT(pexels_id) DO UPDATE SET used_count = used_count + 1
    ''', (niche, keyword, pexels_id, media_path))
    conn.commit()
    conn.close()

def is_pexels_media_heavily_used(pexels_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT used_count FROM media_cache WHERE pexels_id = ?', (pexels_id,))
    result = cursor.fetchone()
    conn.close()
    return result and result[0] > 3 # arbitrary limit to avoid overuse

def download_file(url, path):
    response = requests.get(url, stream=True)
    response.raise_for_status()
    with open(path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

def fetch_from_pexels(keyword: str, niche: str, output_path: str):
    settings = load_config()
    api_key = settings.get("pexels", {}).get("api_key", "")
    
    if not api_key:
        print("Pexels API key missing, using fallback.")
        return get_fallback_media(niche, output_path)

    headers = {"Authorization": api_key}
    
    # Try video search first
    url = f"https://api.pexels.com/videos/search?query={requests.utils.quote(keyword)}&orientation=portrait&per_page=15"
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            videos = data.get("videos", [])
            for v in videos:
                vid_id = v["id"]
                if is_pexels_media_heavily_used(vid_id):
                    continue
                
                # Get the best vertical video file
                video_files = v.get("video_files", [])
                video_files.sort(key=lambda x: x.get('width', 0) * x.get('height', 0), reverse=True)
                
                # Pick a decent resolution that's not massive
                chosen_file = None
                for vf in video_files:
                    if vf.get('width', 0) <= 1080 and vf.get('link'):
                        chosen_file = vf
                        break
                
                if not chosen_file and video_files:
                    chosen_file = video_files[0]
                    
                if chosen_file:
                    link = chosen_file['link']
                    print(f"Downloading Pexels video {vid_id} for keyword '{keyword}'...")
                    download_file(link, output_path)
                    mark_pexels_media_used(niche, keyword, vid_id, output_path)
                    return True
    except Exception as e:
        print(f"Error fetching video from Pexels: {e}")
        
    # Fallback to images if video fails or no videos found
    print("No suitable video found on Pexels, falling back to photos...")
    img_url = f"https://api.pexels.com/v1/search?query={requests.utils.quote(keyword)}&orientation=portrait&per_page=15"
    try:
        response = requests.get(img_url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            photos = data.get("photos", [])
            for p in photos:
                pid = p["id"]
                if is_pexels_media_heavily_used(pid):
                    continue
                
                link = p.get('src', {}).get('large2x') or p.get('src', {}).get('original')
                if link:
                    print(f"Downloading Pexels photo {pid} for keyword '{keyword}'...")
                    download_file(link, output_path)
                    mark_pexels_media_used(niche, keyword, pid, output_path)
                    return True
    except Exception as e:
        print(f"Error fetching photo from Pexels: {e}")

    print("Pexels fetch failed entirely. Using local fallback.")
    return get_fallback_media(niche, output_path)

def get_fallback_media(niche: str, output_path: str):
    fallback_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fallbacks", niche)
    
    if not os.path.exists(fallback_dir):
        # Use generic fallback if niche fallback doesn't exist
        fallback_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fallbacks", "generic")
        os.makedirs(fallback_dir, exist_ok=True)
        
    files = [f for f in os.listdir(fallback_dir) if f.endswith(('.mp4', '.jpg', '.png'))]
    
    if not files:
        print(f"CRITICAL: No fallback media found in {fallback_dir}!")
        return False
        
    chosen = random.choice(files)
    src_path = os.path.join(fallback_dir, chosen)
    
    import shutil
    shutil.copy(src_path, output_path)
    print(f"Used fallback media: {chosen}")
    return True
