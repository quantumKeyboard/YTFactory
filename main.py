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

    args = parser.parse_args()

    if args.run_once:
        print(f"Running pipeline once for niche: {args.niche}")
        run_pipeline(niche=args.niche)

    elif args.batch:
        print(f"Batch mode: generating {args.batch} video(s) for niche: {args.niche} — NO upload.")
        success = 0
        for i in range(args.batch):
            print(f"\n{'='*50}")
            print(f"  Batch video {i+1}/{args.batch}")
            print(f"{'='*50}")
            ok = run_pipeline(upload=False, niche=args.niche)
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
