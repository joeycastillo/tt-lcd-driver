# Lets the unit tests import lcd_model.py from the test/ folder.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
