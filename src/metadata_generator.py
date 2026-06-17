import json
from .llm_helper import load_config, generate_with_streaming

def generate_metadata(topic: str, script_description: str):
    settings = load_config()
    
    prompt = f"""
You are an SEO expert for YouTube Shorts. Generate metadata for a video titled: "{topic}".
The video is about: "{script_description}".

Requirements:
- The title must be under 60 characters, catchy, and MUST include 2-3 relevant hashtags at the end of the title string itself.
- The description must be 2-3 sentences and include a call to action.
- Tags should be a list of 10 highly relevant SEO tags.
- Hashtags should be 3-5 relevant hashtags for YouTube Shorts.

OUTPUT FORMAT:
Strictly output a JSON object matching this schema. No other text.
{{
  "title": "SEO Optimized Title",
  "description": "Engaging description...",
  "tags": ["tag1", "tag2"],
  "hashtags": ["#shorts", "#facts"]
}}
"""
    try:
        response_text = generate_with_streaming(prompt, f"\nGenerating metadata for topic: {topic}")
        if not response_text:
            return None
            
        metadata = json.loads(response_text)
        return metadata
    except Exception as e:
        print(f"\nError generating metadata: {e}")
        return None

if __name__ == "__main__":
    meta = generate_metadata("3 Mind Tricks Your Brain Uses Daily", "Learn how your brain tricks you every single day.")
    print(json.dumps(meta, indent=2))
