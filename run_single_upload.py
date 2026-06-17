import sys
import logging

# Ensure logs directory exists before setting up logging
import os
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"), exist_ok=True)

from src.pipeline import run_pipeline

if __name__ == "__main__":
    print("="*60)
    print("   YOUTUBE SHORTS FACTORY - SINGLE RUN & UPLOAD")
    print("="*60)
    print("This script will generate exactly ONE video and upload it.")
    print("Starting now...\n")
    
    # We force upload=True and run one cycle of the pipeline.
    # Note: Ensure your YouTube OAuth credentials are set up.
    success = run_pipeline(upload=True)
    
    if success:
        print("\n" + "="*60)
        print("SUCCESS! Video has been generated and uploaded to YouTube.")
        print("="*60)
    else:
        print("\n" + "="*60)
        print("FAILED! The pipeline encountered an error.")
        print("Check the logs/factory.log file for more details.")
        print("="*60)
        sys.exit(1)
