# Sivux

Sivux is a visual script editor for [SivuxEngine](../SivuxEngine/README.md) automation scripts. It lets you write Python automation scripts where images are embedded directly inline in the code - instead of referring to image files by string path, you see the actual image in the editor and can visually set the click location on it.

## Features

- **Inline image embedding** - take-and-paste screenshots directly into your script; images are stored as `.png` files next to the `.py` file and shown as buttons in the editor
- **Visual click-location editor** - double-click any image button to open a canvas where you can set the exact pixel the automation should click, see all matches on the current screen, or see the best match in context
- **Live syntax checking** - Python syntax errors are highlighted in red as you type
- **Syntax highlighting** - Python keywords, strings, and comments are coloured via `idlelib`
- **Autocomplete** - word completion from the current file's content and imported modules (triggered automatically, accepted with `Tab` or `Enter`)
- **Search** - incremental search with optional case sensitivity (`Ctrl+F`)
- **Multi-file tabs** - open multiple scripts side by side; unsaved files are marked with `*`
- **Integrated console** - run the current script or a marked selection directly; stdout and stderr stream into the built-in console pane
- **Undo / redo** - full undo stack including image insertions and deletions (`Ctrl+Z` / `Ctrl+Y`) - currently have some issues with images.
- **Zoom** - scale the editor font with `Ctrl+MouseWheel`
- **Persistent settings** - window size, position, last open files, and per-image confidence values are saved across sessions

## Requirements

- **Python 3.12+**
- **Windows** (screenshot and window management rely on Win32 APIs)
- [SivuxEngine](../SivuxEngine/README.md) installed

## Installation

```bash
# 1. Install SivuxEngine
py -m pip install ./SivuxEngine

# 2. Install Sivux GUI dependencies
py -m pip install -r Sivux/requirements.txt
```

## Running

```bash
cd Sivux
py Gui.py
```

## File format

Sivux uses a **folder-based project format**: each script lives in a folder whose name matches the `.py` file inside it.

```
MyScript/
  MyScript.py      ← the Python script
  image1.png       ← images referenced in the script
  image2.png
```

When you open a folder in Sivux it automatically looks for `FolderName/FolderName.py`. Unsaved new files are created in a temporary directory until you use *Save as*.

Images are stored in the `.py` file as:

```python
"image1.png", (0.9, 142, 75)
#               ^     ^   ^
#               |     |   └── y pixel of the click location
#               |     └────── x pixel of the click location
#               └──────────── confidence threshold (0.0–1.0)
```

In the editor these lines are replaced by the actual image button.

## Keybindings

| Key | Action |
|---|---|
| `Ctrl+S` | Save current file |
| `F5` | Run current script |
| `Ctrl+F` | Open / close search |
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `Tab` | Indent selection / accept autocomplete suggestion |
| `Shift+Tab` | Unindent selection |
| `Enter` | New line with auto-indent / accept autocomplete suggestion |
| `Escape` | Close autocomplete / close search |
| `Ctrl+MouseWheel` | Zoom editor font |
| `Ctrl+BackSpace` | Delete word backwards |
| `Ctrl+Delete` | Delete word forwards |
| `Double-click image` | Open picture editor for that image |

### Picture editor

| Input | Action |
|---|---|
| `Ctrl+MouseWheel` | Zoom canvas |
| `Left-click + drag` | Pan canvas |
| `Middle / Right click on image` | Set click location (red dot) |
