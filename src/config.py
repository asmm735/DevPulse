import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Where mutable data lives. Locally this is the project folder; on AWS Lambda set DEVPULSE_BASE_DIR=/tmp/devpulse
BASE = Path(os.getenv("DEVPULSE_BASE_DIR", ROOT))
DATA_DIR = BASE / "data"
RAW_DIR = DATA_DIR / "raw" / "github"
PROCESSED_DIR = DATA_DIR / "processed"
CHECKPOINT_DIR = BASE / "state"
LOG_DIR = BASE / "logs"
# Read-only files shipped with the code
SAMPLE_DIR = ROOT / "data" / "sample" / "github"
CONFIG_PATH = ROOT / "config" / "repositories.yaml"
