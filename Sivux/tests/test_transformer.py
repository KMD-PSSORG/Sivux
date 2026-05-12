"""
Round-trip tests for Transformer.text_to_code.

``text_to_code`` is the most fragile piece of logic in the GUI: it reconstructs
a Python source file from the live state of a tk.Text widget, splicing image
references back in at the correct column positions.

These tests create a real (but hidden) tk.Tk root and a real tk.Text widget,
so they exercise the actual Tk indexing arithmetic used by text_to_code without
needing a full GUI.  No mainloop() is ever called.

Run from the repository root with:
    py -m pytest Sivux/tests/test_transformer.py -v
"""
import tkinter as tk
from unittest.mock import MagicMock

import pytest

from Transformer import Transformer


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def tk_root():
    """Hidden Tk root shared across all tests in this module."""
    root = tk.Tk()
    root.withdraw()
    yield root
    root.destroy()


def _widget(root: tk.Tk) -> MagicMock:
    """Return a MagicMock shaped like MainWidget with a real tk.Text inside."""
    w = MagicMock()
    w.text.text = tk.Text(root)
    w.images = {}
    return w


# ---------------------------------------------------------------------------
# text_to_code - plain text (no images)
# ---------------------------------------------------------------------------

class TestTextToCodeNoImages:
    def test_empty_widget(self, tk_root):
        """An empty Text widget produces a single empty string."""
        w = _widget(tk_root)
        # tk.Text always ends with a trailing newline; splitlines gives ['']
        assert Transformer().text_to_code(w) == [""]

    def test_single_line(self, tk_root):
        w = _widget(tk_root)
        w.text.text.insert("1.0", "from SivuxEngine import *")
        assert Transformer().text_to_code(w) == ["from SivuxEngine import *"]

    def test_multiple_lines(self, tk_root):
        w = _widget(tk_root)
        w.text.text.insert("1.0", "hello\nworld\n!")
        assert Transformer().text_to_code(w) == ["hello", "world", "!"]

    def test_leading_whitespace_preserved(self, tk_root):
        w = _widget(tk_root)
        w.text.text.insert("1.0", "def foo():\n  pass\n  return 1")
        assert Transformer().text_to_code(w) == [
            "def foo():",
            "  pass",
            "  return 1",
        ]

    def test_blank_lines_preserved(self, tk_root):
        w = _widget(tk_root)
        w.text.text.insert("1.0", "a\n\nb")
        assert Transformer().text_to_code(w) == ["a", "", "b"]


# ---------------------------------------------------------------------------
# text_to_code - image reconstruction
# ---------------------------------------------------------------------------

class TestTextToCodeWithImages:
    def test_single_image_reference_appears_in_output(self, tk_root):
        """
        A synthetic image entry (using a real tk.Label as the embedded button)
        is reconstructed with the correct ``"name.png", (conf, x, y)`` syntax.
        """
        w = _widget(tk_root)
        # Insert a line with a placeholder space where the button will sit
        w.text.text.insert("1.0", "wait( )")

        # Embed a real widget so window_names() returns a usable path string
        btn = tk.Label(tk_root, text="img")
        w.text.text.window_create("1.5", window=btn)

        w.images = {
            "icon.png": {
                "button": btn,
                "conf": 0.9,
                "loc": (42, 17),
            }
        }

        result = Transformer().text_to_code(w)
        btn.destroy()

        full_code = "\n".join(result)
        assert '"icon.png"' in full_code
        assert "0.9" in full_code
        assert "42" in full_code
        assert "17" in full_code

    def test_image_reference_format(self, tk_root):
        """Reconstructed image entry uses the expected tuple format."""
        w = _widget(tk_root)
        w.text.text.insert("1.0", " ")

        btn = tk.Label(tk_root, text="img")
        w.text.text.window_create("1.0", window=btn)

        w.images = {
            "logo.png": {
                "button": btn,
                "conf": 0.85,
                "loc": (100, 200),
            }
        }

        result = Transformer().text_to_code(w)
        btn.destroy()

        line = "\n".join(result)
        assert '"logo.png", (0.85, 100, 200)' in line


# ---------------------------------------------------------------------------
# text_to_code - marked range (partial script execution)
# ---------------------------------------------------------------------------

class TestTextToCodeMarkedRange:
    def test_imports_are_prepended(self, tk_root):
        """When a range is selected, top-level imports are always included."""
        w = _widget(tk_root)
        w.text.text.insert("1.0", "import sys\nx = 1\ny = 2\nz = 3")

        result = Transformer().text_to_code(w, start="3.0", end="4.0")

        assert "import sys" in result

    def test_only_selected_lines_are_returned(self, tk_root):
        """Non-import lines outside the marked range are excluded."""
        w = _widget(tk_root)
        w.text.text.insert("1.0", "import sys\nAAA\nBBB\nCCC")

        result = Transformer().text_to_code(w, start="3.0", end="4.0")

        assert any("BBB" in line for line in result)
        assert not any("AAA" in line for line in result)
        assert not any("CCC" in line for line in result)

    def test_leading_indent_is_stripped(self, tk_root):
        """Common leading indentation is stripped from the extracted range."""
        w = _widget(tk_root)
        w.text.text.insert("1.0", "import x\n  line_a\n  line_b\n  line_c")

        result = Transformer().text_to_code(w, start="2.0", end="4.0")

        # The two selected lines should have their shared indent removed
        body = [ln for ln in result if ln not in ("import x",)]
        assert all(not ln.startswith("  ") for ln in body if ln)

    def test_sys_path_appends_are_prepended(self, tk_root):
        """sys.path.append(...) lines are treated like imports."""
        w = _widget(tk_root)
        w.text.text.insert(
            "1.0",
            "sys.path.append('/some/path')\ndo_thing()\nother()",
        )

        result = Transformer().text_to_code(w, start="2.0", end="3.0")

        assert any("sys.path.append" in ln for ln in result)
