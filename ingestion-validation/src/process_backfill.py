
import os
from pathlib import Path
import subprocess
import glob

def curate_backfill():
    # Define paths based on the script location (works in Docker and Host)
    project_root = Path(__file__).resolve().parent.parent.parent
    raw_dir = project_root / "ingestion-validation/data/raw/city=hanoi"
    
    if not raw_dir.exists():
        print(f"Raw dir not found: {raw_dir}")
        return

    # Find all date folders (dt=YYYY-MM-DD)
    date_folders = sorted(list(raw_dir.glob("dt=*")))
    print(f"Found {len(date_folders)} date folders to process.")

    for folder in date_folders:
        date_str = folder.name.split("=")[1]
        print(f"Processing {date_str}...")
        
        cmd = [
            "python3",
            "ingestion-validation/src/validate_and_curate.py",
            "--city", "Hanoi",
            "--date", date_str
        ]
        
        env = os.environ.copy()
        env["PYTHONPATH"] = str(project_root)
        
        try:
            subprocess.run(cmd, cwd=project_root, check=True, env=env)
            print(f"✅ Success for {date_str}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed for {date_str}: {e}")

if __name__ == "__main__":
    curate_backfill()
