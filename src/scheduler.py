from apscheduler.schedulers.blocking import BlockingScheduler
import yaml
import os
from .pipeline import run_pipeline
from .topic_generator import generate_topics

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return yaml.safe_load(f)

def job_wrapper(schedule_time: str):
    print(f"Executing scheduled video pipeline for {schedule_time}")
    run_pipeline(schedule_time)

def start_scheduler():
    settings = load_config()
    scheduler = BlockingScheduler()
    
    # Schedule topic generation at 08:00 AM daily
    scheduler.add_job(lambda: generate_topics("space_facts", 10), 'cron', hour=8, minute=0)
    
    # Schedule video generation/upload based on config
    times = settings['scheduler']['youtube_schedule']
    for t in times:
        h, m = map(int, t.split(':'))
        # Generate the video 30 minutes before upload schedule to ensure readiness
        gen_m = m - 30
        gen_h = h
        if gen_m < 0:
            gen_m += 60
            gen_h -= 1
            
        scheduler.add_job(lambda time_str=t: job_wrapper(time_str), 'cron', hour=gen_h, minute=gen_m)
        print(f"Scheduled video generation for {gen_h:02d}:{gen_m:02d} (Upload at {t})")
        
    print("Scheduler started. Press Ctrl+C to exit.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

if __name__ == "__main__":
    start_scheduler()
