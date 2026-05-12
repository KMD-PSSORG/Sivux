"""
Smoke tests: verify every Sivux module can be imported without crashing.

Catches regressions like module-level code that launches the GUI, missing
imports, or syntax errors introduced during refactoring.

Run from the repository root with:
    py -m pytest Sivux/tests/test_smoke.py
"""


def test_import_exceptions():
    import Exceptions  # noqa: F401


def test_import_markimage():
    import markImage  # noqa: F401


def test_import_fileinstance():
    import FileInstance  # noqa: F401


def test_import_transformer():
    import Transformer  # noqa: F401


def test_import_matches():
    import matches  # noqa: F401


def test_import_autocomplete():
    import AutoComplete  # noqa: F401


def test_import_searchfield():
    import SearchField  # noqa: F401


def test_import_background():
    import Background  # noqa: F401


def test_import_tkconsole():
    import TkConsole  # noqa: F401


def test_import_textfield():
    import Textfield  # noqa: F401


def test_import_picturecanvas():
    import PictureCanvas  # noqa: F401


def test_import_mainwidget():
    import MainWidget  # noqa: F401


def test_import_gui():
    import Gui  # noqa: F401


def test_gui_does_not_launch_on_import():
    """Importing Gui must not open a window or call mainloop().

    Before the ``if __name__ == '__main__':`` guard was added, importing Gui
    would immediately start the Tk event loop and block forever.
    """
    import Gui

    # If we reach this line the import completed without blocking - the guard
    # is in place and MyGUI() was never called.
    assert hasattr(Gui, "MyGUI"), "MyGUI class must be defined in Gui module"
