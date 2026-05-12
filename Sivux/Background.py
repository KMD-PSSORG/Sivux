from PIL import Image
import pyautogui as pya
import tkinter as tk
from markImage import MarkImage
import tempfile

class Background(tk.Frame):
  def __init__(self, parent: tk.Tk, gui):
    tk.Frame.__init__(self, parent)
    self.root = parent
    self.gui = gui
    self.image = None
    self.temp_background_dict: tempfile.TemporaryDirectory = tempfile.TemporaryDirectory(prefix="sivux_", suffix="_background")
    

  def set_background(self):
    # Minimize all tk windows
    self.root.wm_state('withdrawn')
    for toplevel in self.gui.open_toplevels:
      toplevel.wm_state('withdrawn')

    pya.sleep(0.5)
    pya.screenshot(f'{self.temp_background_dict.name}/background.png')

    # Open all tk windows
    self.image = MarkImage(Image.open(f'{self.temp_background_dict.name}/background.png'))
    self.root.deiconify()
    self.root.state('zoomed' if self.gui.fullscreen else 'normal')
    
    for toplevel in self.gui.open_toplevels:
      toplevel.deiconify()
    

  