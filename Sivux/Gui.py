import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from SivuxEngine import wait, PlatformManagerWindows
import os
import tempfile
from PIL import Image
from MainWidget import MainWidget
from Background import Background
from FileInstance import FileInstance
from Transformer import Transformer
from pyautogui import press
import json
from pathlib import Path
import pygetwindow as gw
from platformdirs import user_data_dir


                

class MyGUI:
  def __init__(self):
    sivux_version = 'v1.3.0'
    all_open_windows = gw.getAllTitles()
    if f'Sivux {sivux_version}' in all_open_windows:
      response = tk.messagebox.askyesno("Sivux is already open in another instance", "Are you sure you want to open an aditional instance? This may cause issues with open files.")
      if not response:
        sys.exit(0)
    
    self._settings_path = Path(user_data_dir('Sivux', appauthor=False)) / 'Settings.json'
    # Root widget
    self.root = tk.Tk()
    self.root.title(f'Sivux {sivux_version}')
    # Variables
    self.current_file: FileInstance | None = None
    self.current_copy_path = None
    self.new_file_enumerater = 1 
    self.files: list[FileInstance] = []
    self.temporary_dicts: list[tempfile.TemporaryDirectory] = []
    self.open_toplevels: list[tk.Toplevel] = []
    self.canvas_size = None
    # tk variables
    self.take_screenshot_toggle = tk.BooleanVar(self.root, True)
    # Utils
    self.transformer = Transformer()
    self.platform_manager = PlatformManagerWindows()
    
    # Other widgets
    self.background = Background(self.root, self)
    self.open_file_frame = tk.Frame(self.root)
    self.open_file_frame.pack(side='top', fill='x')
    self.new_file_button = tk.Button(self.open_file_frame, text='+', command=self.create_new_file)
    self.new_file_button.pack(side='left')

    
    self.apply_settings()
    # Bindings
    self.root.bind('<Control-s>', lambda _: self.save_file(False))
    self.root.bind('<F5>', lambda _: self.run_script())
    self.root.protocol('WM_DELETE_WINDOW', lambda: self.save_close())
    self.root.update()
    self.root.bind("<Configure>", self.resize)
    self.menu = tk.Menu(self.root)
    self.menu.add_command(label='Save file', command=lambda: self.save_file(not self.current_file.saved))
    self.menu.add_command(label='Save as', command=lambda: self.save_file(True))
    self.menu.add_command(label='Open file', command=self.open_file)
    self.menu.add_command(label="Run script", command=self.run_script)
    self.menu.add_command(label="Run marked code", command=lambda: self.run_script(True))
    self.menu.add_command(label="Take screenshot", command=self.take_screenshot)
    self.menu.add_command(label="Paste image", command=self.paste_image)

    self.root.configure(menu=self.menu)
    # Start with file-specific items disabled until a file is opened
    self._set_menu_state(False)
    
    self.root.mainloop()      
  
  
  # Menu items that require an open file
  _FILE_MENU_ITEMS = ('Save file', 'Save as', 'Run script', 'Run marked code', 'Paste image')

  def _set_menu_state(self, enabled: bool):
    if not hasattr(self, 'menu'):
      return
    state = tk.NORMAL if enabled else tk.DISABLED
    for label in self._FILE_MENU_ITEMS:
      self.menu.entryconfig(label, state=state)

  def set_default_textfield_height(self, event):
    self.default_textfield_height = event.height

  # Log window size
  def resize(self, event):
    if (event.widget == self.root):
      if (self.root.state() != 'zoomed'):
        self.window_size = [event.width, event.height, event.x, event.y]
      self.fullscreen = 1 if self.root.state() == 'zoomed' else 0

  def apply_settings(self):
    if not(os.path.exists(self._settings_path.parent)):
      os.makedirs(self._settings_path.parent)
     
    if os.path.exists(self._settings_path):
      with open(self._settings_path, encoding='utf-8') as json_file:
        settings = json.load(json_file)
    else:
      with open(self._settings_path, 'w', encoding='utf-8') as json_file:
        json_file.write('{}')
      settings = {}

    # Find borders of screen
    all_display_x = [[screen['rect'][0], screen['rect'][0] + screen['rect'][2]] for screen in self.platform_manager.get_screen_details()]
    min_and_max_x = (min([x for xs in all_display_x for x in xs]), max([x for xs in all_display_x for x in xs]))
    all_display_y = [(screen['rect'][1], screen['rect'][1] + screen['rect'][3]) for screen in self.platform_manager.get_screen_details()]
    min_and_max_y = (min([y for ys in all_display_y for y in ys]), max([y for ys in all_display_y for y in ys]))
 
    if 'windowSize' not in settings:
      settings['windowSize'] = [1500, 1000, 750, 500]

    # If the settings place the widget outside the screen, move it to the main monitor
    win_x, win_y = settings['windowSize'][2], settings['windowSize'][3]
    win_w, win_h = settings['windowSize'][0], settings['windowSize'][1]
    origin_off_screen = (win_x < min_and_max_x[0] or win_x > min_and_max_x[1]
                         or win_y < min_and_max_y[0] or win_y > min_and_max_y[1])
    edge_off_screen   = (win_x + win_w > min_and_max_x[1]
                         or win_y + win_h > min_and_max_y[1])
    if origin_off_screen or edge_off_screen:
      settings['windowSize'][2] = 100
      settings['windowSize'][3] = 100

    self.window_size = settings['windowSize']
    
    if 'canvasSize' not in settings:
      settings['canvasSize'] = [1000, 500, 750, 500]

    self.canvas_size = settings['canvasSize']

    if 'textfieldHeight' not in settings:
      settings['textfieldHeight'] = 240

    self.default_textfield_height = settings['textfieldHeight']

    ws = settings['windowSize']
    self.root.geometry(f'{ws[0]}x{ws[1]}+{ws[2]}+{ws[3]}')
    self.root.update()

    self.fullscreen = 0
    if 'fullscreen' not in settings or settings['fullscreen'] == 1:
      self.fullscreen = 1
      self.root.state('zoomed')

    if 'canvas_fullscreen' not in settings or settings['canvas_fullscreen'] == 1:
      self.canvas_fullscreen = 1
    else:
      self.canvas_fullscreen = 0

    if 'resent_folderpath' in settings and settings['resent_folderpath'] != '':
      self.resent_folderpath = Path(settings['resent_folderpath'])
    else:
      self.resent_folderpath = Path('/')
    
    if 'openfiles' in settings and len(settings['openfiles']):
      for path in settings['openfiles']:
        self.open_file(Path(path))

    if 'screenshot_toggle' in settings:
      self.take_screenshot_toggle.set(settings['screenshot_toggle'])
    else:
      self.take_screenshot_toggle.set(True)

  def cut_text(self):
    if self.current_file is None:
      return "break"
    m = self.current_file.main_widget
    self.copy_text()
    m.text.text.edit_separator()

    m.text.text.delete(tk.SEL_FIRST, tk.SEL_LAST)

    m.text.text.edit_separator()
    return "break"

  def copy_text(self):
    if self.current_file is None:
      return "break"
    m = self.current_file.main_widget
    image_dict = {}
    for picture_name in m.text.text.window_names():
      index = m.text.text.index(picture_name)
      image_dict[index] = [x for x in list(m.images.items()) if str(x[1]['button']) == picture_name][0][1]

    count = m.text.text.count(tk.SEL_FIRST, tk.SEL_LAST)[0]
    selected_text = []
    for i in range(count):
      index = m.text.text.index(f'{m.text.text.index(tk.SEL_FIRST)} + {i} c')
      if (index in [image_index for image_index, _ in image_dict.items()]):
        entry = image_dict[index]
        selected_text.append(f'"{entry["name"]}", ({entry["conf"]}, {entry["loc"][0]}, {entry["loc"][1]})')
      else:
        selected_text.append(m.text.text.get(index))

    self.root.clipboard_clear()
    self.root.clipboard_append("".join(selected_text))

    self.current_copy_path = self.current_file.filepath
    return "break"

  def paste_text(self):
    if self.current_file is None:
      return "break"
    m = self.current_file.main_widget
    text_to_paste = self.root.clipboard_get()

    m.text.text.edit_separator()
    if (m.text.text.tag_ranges(tk.SEL)):
      m.text.text.delete(tk.SEL_FIRST, tk.SEL_LAST)

    self.transformer.code_to_text(text_to_paste.splitlines(keepends=True), m, tk.INSERT, self.current_file.filepath, self.current_copy_path if self.current_copy_path != self.current_file.filepath else None)

    m.text.text.edit_separator()

    return "break"

  def paste_image(self):
    if self.current_file is None:
      return
    self.current_file.main_widget.paste_image()

  def bind_unbind_mainwidget(self, w: MainWidget):    
    w.text.text.bind("<<Cut>>", lambda _: self.cut_text())
    w.text.text.bind("<<Copy>>", lambda _: self.copy_text())
    w.text.text.bind("<<Paste>>", lambda _: self.paste_text())

  def try_close_file(self, file: FileInstance):
    if ((not file.saved) or file.main_widget.text.text.edit_modified()):
      popup = tk.Toplevel()
      lab = tk.Label(popup, text="The file is unsaved, do you want to save before closing?")
      lab.pack()
      b_yes = tk.Button(popup, text="Save before closing", command=lambda: (self._close_file(file) or popup.destroy()) if self.save_file((not file.saved)) else popup.destroy())
      b_yes.pack()
      b_no = tk.Button(popup, text="Close without saving", command=lambda: (self._close_file(file) or popup.destroy()))
      b_no.pack()
    else:
      self._close_file(file)

  def _close_file(self, file: FileInstance):
    closing_file = self.files.pop(file.index)

    if (self.current_file.index == file.index):
      if (len(self.files)):
        self.set_current_file(self.files[-1])
      else:
        self.current_file.main_widget.pack_forget()
        self.current_file = None
        self._set_menu_state(False)
    
    for file_instance in self.files:
      # If the deleted file had a lower index, shift higher-indexed files down by one
      if file_instance.index > file.index:
        file_instance.index -= 1
    
    closing_file.destroy_all()

  def create_new_file(self):
    newdict = tempfile.TemporaryDirectory(prefix="sivux_", suffix="_unsaved_files")
    self.temporary_dicts.append(newdict)

    filepath = Path(f'{newdict.name}/new_file{self.new_file_enumerater}.py')
    
    name_var = tk.StringVar(self.root, filepath.name)
    w = MainWidget(self.root, self, path=filepath, background=self.background, screenshot_toggle=self.take_screenshot_toggle, height=self.default_textfield_height, transformer=self.transformer)
    
    wait(1)
    w.text.bind('<Configure>', lambda event: self.set_default_textfield_height(event))

    self.bind_unbind_mainwidget(w)

    w.pack(fill=tk.BOTH, expand=True)
    
    newfile = FileInstance(index=len(self.files), name=name_var, filepath=filepath, main_widget=w, saved=False, button_frame=self.open_file_frame, open_func=self.set_current_file, close_func=self.try_close_file)
    self.files.append(newfile)
    self.set_current_file(newfile)

    self.new_file_enumerater += 1
    self.new_file_button.pack_forget()
    self.new_file_button.pack(side='left')

  def run_script(self, marked: bool=0):
    if self.current_file is None:
      return
    state = 'zoomed' if self.root.state() == 'zoomed' else 'normal'
    self.root.state('withdraw')

    if self.current_file.main_widget.text.text.tag_ranges(tk.SEL) and marked:
      marked_temp_dict = tempfile.TemporaryDirectory(prefix="Sivux_", suffix="_run")
      filepath = f'{marked_temp_dict.name}/run.py'

      code_lines = self.transformer.text_to_code(self.current_file.main_widget, self.current_file.main_widget.text.text.index(tk.SEL_FIRST), self.current_file.main_widget.text.text.index(tk.SEL_LAST))

      # Write the code into the file
      with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines([line + '\n' for line in code_lines])

      # Move images
      for file in os.listdir(self.current_file.filepath.parent):
        if(file.endswith(".png")):
          i = Image.open(f'{self.current_file.filepath.parent}/{file}')
          i.save(f'{marked_temp_dict.name}/{file}')

      self.current_file.main_widget.console.run_script(filepath)
      marked_temp_dict.cleanup()
    else:
      
      self.save_file(False)
      self.current_file.main_widget.console.run_script(self.current_file.filepath)
    self.root.state(state)
    self.root.deiconify()

  def delete_temp_and_close(self):
    # Save settings
    try:
      with open(self._settings_path, encoding='utf-8') as json_file:
        settings = json.load(json_file)
        settings['openfiles'] = [file.filepath.__str__() for file in self.files if file.saved]
        settings['resent_folderpath'] = self.resent_folderpath.__str__()

        if self.root.state() == "zoomed":
          settings['fullscreen'] = 1
        else:
          settings['fullscreen'] = 0
    
        settings['windowSize'] = self.window_size
        
        settings['canvasSize'] = self.canvas_size
        settings['canvas_fullscreen'] = self.canvas_fullscreen

        settings['screenshot_toggle'] = self.take_screenshot_toggle.get()
        settings['textfieldHeight'] = self.default_textfield_height
      
      with open(self._settings_path, 'w', encoding='utf-8') as json_file:
        json.dump(settings, json_file, indent=2)
    except Exception as e:
      print(e)

    # Close all canvas before cleanup
    # Otherwise images would be in use
    for file in self.files:
      if (file.main_widget.canvas):
        file.main_widget.canvas.destroy()
    # Cleanup may not succed if files are in use
    # They will be cleaned up later with garbage collection
    try:
      self.background.temp_background_dict.cleanup()
    except Exception as e:
      print("Error cleaning background temp dict:", e)
      print("Skipping...")
    # Close program
    self.root.destroy()

  def save_close(self):
    not_saved = []
    for file_instance in self.files:
      text = file_instance.main_widget.text.text
      has_content = not text.compare("end-1c", "==", "1.0")
      # Prompt if unsaved with actual content, or if edits were made since last save
      if (not file_instance.saved and has_content) or text.edit_modified():
        not_saved.append(file_instance)
      else:
        try:
          file_instance.remove_unused_images()
        except Exception as e:
          print("Error removing images:", e)
          print("Skipping...")
    if (len(not_saved)):
      popup = tk.Toplevel()
      lab = tk.Label(popup, text="Some files have not been saved, are you sure you want to close without saving?")
      lab.pack()
      b_yes = tk.Button(popup, text="Save before closing", command=lambda: self.save_before_close(not_saved))
      b_yes.pack()
      b_no = tk.Button(popup, text="Close without saving", command=self.delete_temp_and_close)
      b_no.pack()
    else:
      self.delete_temp_and_close()
      
  def save_before_close(self, not_saved: list[FileInstance]):
    success = True
    for file_instance in not_saved:
      self.current_file = file_instance
      file_success = self.save_file(not file_instance.saved)
      if (file_success):
        try:
          file_instance.remove_unused_images()
        except Exception as e:
          print("Error removing images:", e)
          print("Skipping...")
      success = file_success and success
    if (success):
      self.delete_temp_and_close()

  def set_current_file(self, file: FileInstance):
    if (self.current_file):
      self.current_file.main_widget.pack_forget()
    self.current_file = file
    file.main_widget.pack(fill=tk.BOTH, expand=True)
    file.main_widget.text.text.focus()
    self._set_menu_state(True)

  def take_screenshot(self):
    state = 'zoomed' if self.root.state() == 'zoomed' else 'normal'
    self.root.iconify()
    wait(1)
    press("printscreen")
    wait(8) # Wait for printescrren to activate
    self.root.deiconify()
    self.root.state(state)
  

  def open_file(self, file_path=None):
    # Ask for file_path, will return error if window is closed back down
    if file_path is None:
      # Ask for a directory
      file_path = filedialog.askdirectory(initialdir = self.resent_folderpath,
                                              title = "Select a File")
      # If window is closed, return
      if (file_path == ''):
        return
      file_path = Path(file_path)

      # Folder was not selected
      if (not file_path.is_dir()):
        return

      self.resent_folderpath = file_path.parent
      file_path = Path(file_path.__str__() + '/' + file_path.name + '.py')

      # No file in folder, ask wheter to pick a file instead
      if (not file_path.is_file()):
        response = messagebox.askyesno("No file found", "Do you want to select a file instead?")
        if not response:
          return
        file_path = Path(filedialog.askopenfilename(initialdir = self.resent_folderpath,
                                                title = "Select a File",
                                                filetypes = (("Python", "*.py*"),
                                                             ("all files", "*.*"))))
        if (not file_path.is_file()):
          return
        self.resent_folderpath = file_path.parent.parent

    name_var = tk.StringVar(self.root, file_path.name)
    w = MainWidget(self.root, self, file_path, self.background, self.take_screenshot_toggle, self.default_textfield_height, self.transformer)
    w.text.bind('<Configure>', lambda event: self.set_default_textfield_height(event))

    self.bind_unbind_mainwidget(w)

    try:
      with open(file_path, encoding='utf-8') as f:
        raw_code = f.readlines()
    except FileNotFoundError:
      messagebox.showerror("File not found", f"Could not open '{file_path.name}'. The file may have been moved or deleted.")
      w.destroy()
      return
    except PermissionError:
      messagebox.showerror("Permission denied", f"Could not read '{file_path.name}'. Check that the file is not locked by another program.")
      w.destroy()
      return
    except UnicodeDecodeError:
      messagebox.showerror("Encoding error", f"Could not read '{file_path.name}'. The file does not appear to be valid UTF-8.")
      w.destroy()
      return
    except OSError as e:
      messagebox.showerror("Could not open file", f"An unexpected error occurred while opening '{file_path.name}':\n{e}")
      w.destroy()
      return

    w.setPath(file_path)
    try:
      w = self.transformer.code_to_text(raw_code, w, path=file_path)
      # Reset both undo stacks
      w.text.text.edit_reset()
      w.text.image_undo_stack = []
    except Exception as e:
      print(f"Error: {e.with_traceback(None)}")
      print("Could not convert file... Opting for default")
      w.text.text.delete('1.0', tk.END)
      for codeline in raw_code:
        w.text.text.insert(tk.END, codeline)

    w.text.text.edit_modified(False)
    
    opened_file = FileInstance(index=len(self.files), name=name_var, filepath=file_path, main_widget=w, saved=True, button_frame=self.open_file_frame, open_func=self.set_current_file, close_func=self.try_close_file)
    self.files.append(opened_file)
    self.set_current_file(opened_file)
    self.new_file_button.pack_forget()
    self.new_file_button.pack(side='left')
    #self.set_current_file(filename)

  def save_file(self, save_as):
    if self.current_file is None:
      return False
    file_instance = self.current_file
    current_file_widget = self.current_file.main_widget
    
    code_lines = self.transformer.text_to_code(current_file_widget)

    try:
      old_filepath = file_instance.filepath
      # If save as action, ask for location
      if save_as:
        self._save_as(file_instance=file_instance, old_filepath=old_filepath)

      # Write the code into the file
      with open(file_instance.filepath, 'w', encoding='utf-8') as f:
        f.writelines([line + '\n' for line in code_lines])

      if file_instance.saved:
        current_file_widget.text.text.edit_modified(False)

      # Return success
      return True
    except FileNotFoundError as e:
      file_instance.filepath = old_filepath
      print("File not saved", e)
      return False
  
  def _save_as(self, file_instance: FileInstance, old_filepath: Path):
    selected_folderpath = filedialog.asksaveasfilename(initialdir = "/")

    if (selected_folderpath is None or selected_folderpath.strip() == ""):
      raise FileNotFoundError()
    
    filename = Path(selected_folderpath).name
     
    # Folder and .py file share name
    file_instance.filepath = Path(selected_folderpath) / filename / f'{filename}.py'
    file_instance.name.set(f'{filename}.py')
    file_instance.main_widget.setPath(file_instance.filepath)
    print(file_instance.filepath)
    if (not os.path.exists(file_instance.filepath.parent)):
      os.makedirs(file_instance.filepath.parent)

    for file in os.listdir(old_filepath.parent):
      if(file.endswith(".png")):
          i = Image.open(f'{old_filepath.parent}/{file}')
          i.save(f'{file_instance.filepath.parent}/{file}')
    
    file_instance.button.set_name(file_instance.name.get())
    # File has now been saved as "location", and is marked so
    file_instance.saved = True


if __name__ == '__main__':
  MyGUI()