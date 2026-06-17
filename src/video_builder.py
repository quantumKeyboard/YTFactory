import os
import subprocess
import random

def build_video(scenes: list, audio_path: str, ass_path: str, output_path: str):
    print(f"Building video purely with FFmpeg... Output: {output_path}")
    
    # Check for background music
    music_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "music")
    music_path = None
    if os.path.exists(music_dir):
        music_files = [f for f in os.listdir(music_dir) if f.endswith('.mp3')]
        if music_files:
            music_path = os.path.join(music_dir, random.choice(music_files))
            
    ffmpeg_cmd = ['ffmpeg', '-y']
    
    # 1. Add all inputs
    filter_complex = []
    video_streams = []
    
    for i, scene in enumerate(scenes):
        media_path = scene['image_path'] # Now could be video or image
        duration = scene['duration']
        
        # Determine if it's an image or video based on extension (or attempt both)
        is_image = media_path.lower().endswith(('.jpg', '.jpeg', '.png'))
        
        if is_image:
            ffmpeg_cmd.extend(['-loop', '1', '-t', str(duration), '-i', media_path])
            # Apply zoompan for image
            # zoom from 1 to 1.1 slowly, centered.
            # zoompan requires defining frames per second, we'll assume 30
            frames = int(duration * 30)
            vf = f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,zoompan=z='min(zoom+0.0015,1.1)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30[v{i}]"
            filter_complex.append(vf)
        else:
            ffmpeg_cmd.extend(['-t', str(duration), '-i', media_path])
            # For video, just scale and crop
            vf = f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30[v{i}]"
            filter_complex.append(vf)
            
        video_streams.append(f"[v{i}]")
        
    # Concat all video streams
    concat_filter = "".join(video_streams) + f"concat=n={len(scenes)}:v=1:a=0[vconcat]"
    filter_complex.append(concat_filter)
    
    # Subtitles filter requires escaping the path for FFmpeg on Windows/Unix
    # On Windows, C:\path\to\file.ass needs to be formatted for the filter string
    escaped_ass = ass_path.replace('\\', '/').replace(':', '\\:')
    
    # Apply subtitles to the concatenated video
    filter_complex.append(f"[vconcat]ass='{escaped_ass}'[vfinal]")
    
    # Add Audio inputs
    audio_idx = len(scenes)
    ffmpeg_cmd.extend(['-i', audio_path])
    
    if music_path:
        music_idx = audio_idx + 1
        ffmpeg_cmd.extend(['-stream_loop', '-1', '-i', music_path])
        # Mix the main audio with the background music
        # Ducking: sidechaincompress lowers BGM when main audio speaks
        filter_complex.append(f"[{music_idx}:a]volume=0.2[bgm_vol]")
        filter_complex.append(f"[{audio_idx}:a]asplit[main_audio][main_for_sc]")
        filter_complex.append(f"[bgm_vol][main_for_sc]sidechaincompress=threshold=0.08:ratio=4:attack=5:release=100[bgm_ducked]")
        filter_complex.append(f"[main_audio][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2[afinal]")
        map_audio = "[afinal]"
    else:
        map_audio = f"{audio_idx}:a"
        
    # Construct final command
    ffmpeg_cmd.extend([
        '-filter_complex', ";".join(filter_complex),
        '-map', '[vfinal]',
        '-map', map_audio,
        '-c:v', 'libx264',
        '-preset', 'fast',
        '-pix_fmt', 'yuv420p',
        '-c:a', 'aac',
        '-shortest',
        output_path
    ])
    
    print(f"Executing FFmpeg command: {' '.join(ffmpeg_cmd)}")
    try:
        subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print(f"Video built successfully: {output_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg Error: {e.stderr.decode('utf-8')}")
        return False
