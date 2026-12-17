"""Portal entry point for the USD Funding Map dashboard."""
from pathlib import Path
import runpy
import sys

project_dir = Path(__file__).resolve().parents[1] / "usd-funding-map"
sys.path.insert(0, str(project_dir))
runpy.run_path(str(project_dir / "app.py"), run_name="__main__")
