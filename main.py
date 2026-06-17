import argparse
import logging
import os

# Set up structured logging to /logs/factory.log
log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(log_dir, "factory.log"), encoding="utf-8"),
        logging.StreamHandler()
    ]
)

from src.llm_helper import get_llm_mode   # triggers the interactive prompt early
from src.pipeline import run_pipeline
from src.scheduler import start_scheduler
from src.topic_generator import generate_topics


def main():
    parser = argparse.ArgumentParser(
        description="YouTube Shorts Factory",
        formatter_class=argparse.RawTextHelpFormatter
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        '--run-once',
        action='store_true',
        help='Run the full pipeline once immediately (uses upload setting from config).'
    )
    group.add_argument(
        '--batch',
        type=int,
        metavar='N',
        help='Generate N videos in a row WITHOUT uploading, for manual review.'
    )
    group.add_argument(
        '--generate-topics',
        type=str,
        metavar='NICHE',
        help='Generate and store topics for a specific niche (e.g. space_facts).'
    )
    parser.add_argument(
        '--niche',
        type=str,
        default='space_facts',
        help='Niche to use when running the pipeline (default: space_facts).'
    )
    parser.add_argument(
        '--mode',
        type=str,
        choices=['local', 'cloud'],
        default=None,
        help='Override LLM mode without interactive prompt (local | cloud).'
    )
    parser.add_argument(
        '--topic',
        type=str,
        default=None,
        metavar='"TOPIC"',
        help='Generate a video for a specific topic directly, skipping the topic queue.\n'
             'Example: --topic "Why do cats purr?"'
    )

    args = parser.parse_args()

    # If user passed --mode, set it now before get_llm_mode() triggers the prompt
    if args.mode:
        from src.llm_helper import set_llm_mode
        set_llm_mode(args.mode)
        print(f"[LLM] Mode overridden via --mode flag: {args.mode.upper()}")
    else:
        # Trigger the interactive selection now so we don't hit it mid-pipeline
        get_llm_mode()

    # ── Dispatch ──────────────────────────────────────────────────────────────

    if args.run_once:
        if args.topic:
            print(f"Running pipeline once for topic: {args.topic}")
        else:
            print(f"Running pipeline once for niche: {args.niche}")
        run_pipeline(niche=args.niche, topic=args.topic)

    elif args.batch:
        if args.topic:
            print(f"Batch mode: generating {args.batch} video(s) for topic: {args.topic} — NO upload.")
        else:
            print(f"Batch mode: generating {args.batch} video(s) for niche: {args.niche} — NO upload.")
        success = 0
        for i in range(args.batch):
            print(f"\n{'='*50}")
            print(f"  Batch video {i+1}/{args.batch}")
            print(f"{'='*50}")
            ok = run_pipeline(upload=False, niche=args.niche, topic=args.topic)
            if ok:
                success += 1
            else:
                print(f"Video {i+1} failed. Moving to next.")
        print(f"\nBatch complete: {success}/{args.batch} videos generated successfully.")
        print(f"Check output/videos/ to review before uploading.")

    elif args.generate_topics:
        print(f"Generating topics for niche: {args.generate_topics}")
        generate_topics(args.generate_topics, 50)

    else:
        print("Starting scheduled background worker...")
        print("Use --run-once or --batch N to test manually.")
        start_scheduler()


if __name__ == "__main__":
    main()
