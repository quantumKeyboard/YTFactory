import json
from .llm_helper import load_config, generate_with_streaming

def generate_script(topic: str):
    settings = load_config()
    
    prompt = f"""
You are an expert, highly accurate scriptwriter for YouTube Shorts. Write a script for the following topic: "{topic}"

CRITICAL SCRIPT RULES:
- The script MUST be 100% factually true, coherent, and highly educational. NO random or made-up information.
- The total video duration should be between 30 and 45 seconds.
- Create 4 to 6 scenes.
- Each scene must have a 'duration' (in seconds, e.g., 5.0, 7.5).
- Each scene must have a 'search_keyword' for fetching stock video.
The search keyword must be 2-4 words long (e.g. "black hole space", "human brain neurons", "athlete sprinting track") and suitable for querying a stock video platform. Do NOT use long descriptive sentences.
Keep the narration punchy, coherent, and engaging. The first scene MUST be a strong factual hook.

CRITICAL NARRATION RULES FOR TEXT-TO-SPEECH:
- Use proper punctuation! Insert commas (,) for natural speaking pauses and breaths.
- End every single scene's narration with a period (.) or question mark (?).
- Write short, conversational sentences. Avoid long run-on sentences.

OUTPUT FORMAT:
Strictly output a JSON object matching this schema. No other text or markdown.
{{
  "title": "A catchy title for the video #shorts #facts",
  "hook": "The opening sentence to grab attention",
  "description": "A short 2 sentence description for YouTube",
  "tags": ["tag1", "tag2", "tag3"],
  "scenes": [
    {{
      "duration": 5,
      "narration": "The exact words spoken in this scene.",
      "search_keyword": "black hole space"
    }}
  ]
}}
"""
    
    try:
        response_text = generate_with_streaming(prompt, f"\nGenerating script for topic: {topic}")
        if not response_text:
            return None
            
        script = json.loads(response_text)
        return script
        
    except Exception as e:
        print(f"\nError generating script: {e}")
        return None

if __name__ == "__main__":
    script = generate_script("3 Mind Tricks Your Brain Uses Daily")
    print(json.dumps(script, indent=2))
