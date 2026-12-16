import os
import sys
from pathlib import Path

# UTE_V02_SRC lets the mutation check point the suite at a mutated copy of src/
SRC = Path(os.environ.get("UTE_V02_SRC", Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(SRC))
