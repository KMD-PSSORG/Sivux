import tkinter as tk
from MainWidget import MainWidget
from OpenFileButton import OpenFileButton
import os, re
from pathlib import Path

class FileInstance:
  def __init__(self, index: int, name: tk.StringVar, filepath: Path, main_widget: MainWidget, saved: bool, button_frame: tk.Frame, open_func, close_func):
    self.index = index
    self.name: tk.StringVar = name
    self.filepath: Path = filepath
    self.main_widget: MainWidget = main_widget
    
    self.saved = saved
    self.open_func = open_func
    self.close_func = close_func

    self.button: OpenFileButton = OpenFileButton(button_frame, name=self.name, open_func=self.open, close_func=self.close)
    self.button.pack(side='left')

    self.main_widget.text.text.bind('<<Modified>>', func=self.modified)
    
  def modified(self, _):
    if (self.main_widget.text.text.edit_modified()):
      self.button.set_unsaved()
    else:
      self.button.set_saved()

  def open(self):
    self.open_func(self)

  def close(self):
    self.close_func(self)

  def destroy_all(self):
    self.main_widget.destroy()
    self.button.destroy()

  def get_index(self):
    return self.index

  def remove_unused_images(self):
    image_list = [x[0] for x in list(filter(lambda x: str(x[1]['button']) in [button for button in self.main_widget.text.text.window_names()], list(self.main_widget.images.items())))]
    # Find imagenames in text, do not delete these even if they dont appear as an image widget in the text widget (fail safe)
    with open(self.filepath, encoding='utf8') as f:
      images_from_text = [Path(img.group()[1:-1]).name for img in re.finditer(r'["\'`][\/0-å\- ]+.png["\'`]', "".join(f.readlines()))]

    # Remove all images not in the text widget or in the .py code
    for file in os.listdir(self.filepath.parent):
      if file.endswith('.py') or file.endswith('.pyc') or file == '__pycache__':
        continue
      if (file.endswith(".png") and file not in image_list and file not in images_from_text):
        os.remove(f'{self.filepath.parent}/{file}')
