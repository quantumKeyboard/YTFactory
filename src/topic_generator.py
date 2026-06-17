import json
import os
from .database import add_topics
from .llm_helper import load_config, load_niches, generate_with_streaming

def generate_topics(niche_id: str, count: int = 50):
    settings = load_config()
    niches = load_niches()

    niche_config = next((n for n in niches if n['id'] == niche_id), None)

    if not niche_config:
        # Build a sensible fallback from the niche_id string itself
        friendly_name = niche_id.replace('_', ' ').title()
        print(f"  ℹ  '{niche_id}' not found in niches.yaml — using auto-generated prompt for \"{friendly_name}\".")
        known = [n['id'] for n in niches]
        print(f"     Known niches: {', '.join(known)}")
        niche_config = {
            'id': niche_id,
            'name': friendly_name,
            'prompt_modifier': (
                f"Focus on the most mind-blowing, surprising, and scientifically accurate facts "
                f"about {friendly_name}. Keep each topic catchy and accessible."
            ),
        }
    
    prompt = f"""Generate exactly {count} YouTube Shorts video topics for the niche: "{niche_config['name']}".
{niche_config['prompt_modifier']}

Rules:
- Topics MUST be TRUE, VERIFIABLE, and MIND-BLOWING SCIENTIFIC OR HISTORICAL FACTS. No made-up or generic statements.
- Topics must be catchy and create intense curiosity.
- Each topic is a short sentence (under 80 characters).
- No duplicates.

Return ONE single JSON array containing all {count} topics as strings.
Example output: ["The Sahara Desert used to be a lush green rainforest", "Neutron stars are so dense a teaspoon weighs a billion tons"]

Do not number them. Do not use multiple arrays. Output the array only."""

    try:
        response_text = generate_with_streaming(prompt, f"Generating {count} topics for niche {niche_config['name']}...")
        if not response_text:
            return []

        # --- Robust parser: handles both correct and per-line-array formats ---
        topics = []

        # Attempt 1: parse as a single JSON value
        try:
            parsed = json.loads(response_text)
            if isinstance(parsed, list):
                topics = [str(t) for t in parsed if t]
            elif isinstance(parsed, dict) and "topics" in parsed:
                topics = [str(t) for t in parsed["topics"] if t]
        except json.JSONDecodeError:
            pass

        # Attempt 2: model returned one array per line — merge them all
        if not topics:
            for line in response_text.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed = json.loads(line)
                    if isinstance(parsed, list):
                        topics.extend([str(t) for t in parsed if t])
                    elif isinstance(parsed, str):
                        topics.append(parsed)
                except json.JSONDecodeError:
                    # If the line is just a plain quoted string, strip the quotes
                    stripped = line.strip('"').strip("'").strip(",")
                    if stripped and len(stripped) > 5:
                        topics.append(stripped)

        if not topics:
            print("Error: Could not extract any topics from LLM response.")
            return []

        added = add_topics(niche_id, topics)
        print(f"\n✓ Generated {len(topics)} topics, {added} new added to database.")
        return topics

    except Exception as e:
        print(f"Error generating topics: {e}")
        return []

if __name__ == "__main__":
    generate_topics("space_facts", 10)
