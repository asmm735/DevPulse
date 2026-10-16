from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw" / "github"
SAMPLE_DIR = DATA_DIR / "sample" / "github"
PROCESSED_DIR = DATA_DIR / "processed"
CHECKPOINT_DIR = ROOT / "state"
LOG_DIR = ROOT / "logs"
CONFIG_PATH = ROOT / "config" / "repositories.yaml"
