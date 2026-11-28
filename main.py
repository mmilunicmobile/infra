import subprocess
import sys
from pathlib import Path
import time

def self_update():
    before = subprocess.check_output(
        ["git", "rev-parse", "HEAD"]
    )

    subprocess.run(["git", "pull", "--ff-only"], check=True)

    after = subprocess.check_output(
        ["git", "rev-parse", "HEAD"]
    )

    if before != after:
        sys.exit(0)

def update_all():
    self_update()
    
    for script in sorted(Path("deployments").glob("*.py")):
        subprocess.run([sys.executable, str(script)])

def main():
    while True:
        update_all()
        time.sleep(30)
    

if __name__ == "__main__":
    main()