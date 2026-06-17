import os
import datetime
from faster_whisper import WhisperModel

def format_ass_time(seconds):
    td = datetime.timedelta(seconds=seconds)
    # format: H:MM:SS.cs (centiseconds)
    hours, remainder = divmod(td.seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    centiseconds = int(td.microseconds / 10000)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

def generate_subtitles(audio_path: str, output_ass_path: str):
    print(f"Generating fast subtitles for {audio_path}...")
    try:
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, info = model.transcribe(audio_path, word_timestamps=True)
        
        with open(output_ass_path, "w", encoding="utf-8") as f:
            # ASS Header
            f.write("[Script Info]\n")
            f.write("ScriptType: v4.00+\n")
            f.write("PlayResX: 1080\n")
            f.write("PlayResY: 1920\n\n")
            
            # Styles
            f.write("[V4+ Styles]\n")
            f.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
            # Style: Default (White text, black outline, centered)
            f.write("Style: Default,Impact,110,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,2,5,10,10,600,1\n")
            # Style: Highlight (Yellow text for word-level highlighting)
            f.write("Style: Highlight,Impact,110,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,2,5,10,10,600,1\n\n")
            
            # Events
            f.write("[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            
            for segment in segments:
                for word in segment.words:
                    start_str = format_ass_time(word.start)
                    end_str = format_ass_time(word.end)
                    text = word.word.strip()
                    if text:
                        # Add a pop animation: scale from 150% to 100% over the duration of the word
                        ass_text = f"{{\\fscx150\\fscy150\\t(0,150,\\fscx100\\fscy100)}}{text}"
                        f.write(f"Dialogue: 0,{start_str},{end_str},Highlight,,0,0,0,,{ass_text}\n")
                        
        print(f"Saved ASS subtitles to {output_ass_path}")
        return True
    except Exception as e:
        print(f"Error generating subtitles: {e}")
        return False

if __name__ == "__main__":
    audio_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "audio", "test.wav")
    ass_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "subtitles", "test.ass")
    if os.path.exists(audio_file):
        generate_subtitles(audio_file, ass_file)
