"""
Shared setup for Sivux tests.

Adds the Sivux source directory to sys.path so that all Sivux modules can be
imported by name (e.g. ``import Transformer``) without the tests needing to
live inside the Sivux directory itself.

Run from the repository root with:
    py -m pytest Sivux/tests/
"""
import sys
from pathlib import Path

SIVUX_DIR = Path(__file__).parent.parent
if str(SIVUX_DIR) not in sys.path:
    sys.path.insert(0, str(SIVUX_DIR))
