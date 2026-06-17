import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

def generate_thumbnail(title: str, first_media_path: str, output_path: str):
    """
    Extracts a frame from the first scene's video (or copies the image),
    then overlays bold title text using PIL.
    """
    print(f"Generating thumbnail for: {title}")
    frame_path = output_path.replace(".png", "_raw_frame.jpg")
    
    is_image = first_media_path.lower().endswith(('.jpg', '.jpeg', '.png'))
    
    if is_image:
        # Just use the image directly
        frame_path = first_media_path
    else:
        # Extract a frame from the video at 1 second using FFmpeg
        cmd = [
            'ffmpeg', '-y',
            '-ss', '1',
            '-i', first_media_path,
            '-vframes', '1',
            '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920',
            frame_path
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            print(f"FFmpeg frame extraction failed: {e.stderr.decode()}")
            frame_path = first_media_path if is_image else None
            
    if not frame_path or not os.path.exists(frame_path):
        print("No frame available for thumbnail, skipping thumbnail generation.")
        return False
        
    try:
        img = Image.open(frame_path).convert("RGBA")
        # Ensure size is correct
        if img.size != (1080, 1920):
            img = img.resize((1080, 1920), Image.LANCZOS)
        
        # Dark gradient overlay at the bottom for text readability
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        draw_overlay = ImageDraw.Draw(overlay)
        for y in range(900, 1920):
            alpha = int(180 * (y - 900) / (1920 - 900))
            draw_overlay.line([(0, y), (1080, y)], fill=(0, 0, 0, alpha))
        img = Image.alpha_composite(img, overlay)
        
        draw = ImageDraw.Draw(img)
        
        # Load font — try Impact, fall back to default
        font_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets", "fonts", "impact.ttf"
        )
        font_size = 110
        try:
            font = ImageFont.truetype(font_path, font_size)
        except Exception:
            try:
                font = ImageFont.truetype("impact.ttf", font_size)
            except Exception:
                font = ImageFont.load_default()
                print("Warning: Could not find Impact font, using default.")
        
        # Word-wrap the title
        words = title.upper().split()
        lines, current = [], []
        for word in words:
            current.append(word)
            test_bbox = draw.textbbox((0, 0), " ".join(current), font=font)
            if test_bbox[2] > 1000:
                if len(current) > 1:
                    lines.append(" ".join(current[:-1]))
                    current = [word]
                else:
                    lines.append(word)
                    current = []
        if current:
            lines.append(" ".join(current))
        
        # Draw text starting near the bottom
        total_h = len(lines) * (font_size + 15)
        y_start = 1920 - total_h - 80
        
        outline = 6
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            line_w = bbox[2] - bbox[0]
            x = (1080 - line_w) // 2
            # Black outline
            for dx in range(-outline, outline + 1):
                for dy in range(-outline, outline + 1):
                    if dx != 0 or dy != 0:
                        draw.text((x + dx, y_start + dy), line, font=font, fill=(0, 0, 0, 255))
            # Yellow fill for high CTR
            draw.text((x, y_start), line, font=font, fill=(255, 220, 0, 255))
            y_start += font_size + 15
        
        img.convert("RGB").save(output_path, "PNG")
        print(f"Thumbnail saved to {output_path}")
        return True
        
    except Exception as e:
        print(f"Error generating thumbnail: {e}")
        return False
