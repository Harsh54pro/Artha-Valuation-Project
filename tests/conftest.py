"""Lets the tests find the project folder, wherever they are started from."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
