import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageGrab, Image, ImageFile
import time
from markImage import MarkImage
from PictureCanvas import PictureCanvas
from TkConsole import TkConsole
from Textfield import Textfield
from pathlib import Path
from Background import Background
import idlelib.colorizer as ic
import idlelib.percolator as ip
import ast

class MainWidget(tk.Frame):
  def __init__(self, parent: tk.Widget, gui, path: Path, background: Background, screenshot_toggle: tk.BooleanVar, height: int, transformer):
    super().__init__(parent)
    self.transformer = transformer
    # Variables
    self.images = dict()
    self._path = path
    # tk variables
    self.screenshot_toggle = screenshot_toggle
    # Widgets
    self.background = background
    self.canvas = None
    self.gui = gui
    # Navigator
    self.frame_navigator_full = tk.PanedWindow(self, orient=tk.VERTICAL, relief='raised', bd=4, width=750)
      # Textwidget
    self.text = Textfield(self.frame_navigator_full)
    self.cdg = ic.ColorDelegator()
    self.cdg.tagdefs['COMMENT'] = {'foreground': 'green', 'background': '#ffffff'}
    self.cdg.recolorize_main = self._recolorize_main
    ip.Percolator(self.text.text).insertfilter(self.cdg)
    self.text.unbind("<<Paste>>")
    self.text.pack()
    self.frame_navigator_full.add(self.text, height=height)
      # Console widget
    self.console = TkConsole(self.frame_navigator_full)
    self.frame_navigator_full.add(self.console)
    self.frame_navigator_full.pack(expand=True, fill=tk.BOTH, side='bottom')

    # Bindings to text widget
    self.text.text.bind('<Control-BackSpace>', self.delete_whole_word)
    self.text.text.bind('<Control-Delete>', self.delete_whole_word)
    self.text.text.bind('<BackSpace>', self.check_if_image_is_being_deleted)
    self.text.text.bind('<Delete>', self.check_if_image_is_being_deleted)
    self.text.text.bind('<KeyRelease>', self.check_syntax, add='+')

  
  def check_syntax(self, event=None):
    text = '\n'.join(self.transformer.text_to_code(self))

    try:
      ast.parse(text)
      # No syntax error: remove any previous error highlight
      self.text.text.tag_remove("syntax_error", "1.0", tk.END)
    except SyntaxError as e:
      print(e)
      # Highlight the error line
      lineno = e.lineno
      self.text.text.tag_add("syntax_error", f"{lineno}.0", f"{lineno}.end")
      self.text.text.tag_config("syntax_error", foreground="red", underline=True)
  
  def check_if_image_is_being_deleted(self, event):
    '''
      Cases for deletion of a single character
    '''
    # Check if area is marked
    if not (self.text.text.tag_ranges(tk.SEL)):
     
      if (event.keysym == "BackSpace"):
        # Check if the character before the cursor is an image
        index_before = self.text.text.index(tk.INSERT + "-1c")
        for name in self.text.text.window_names():
          if (self.text.text.compare(name, "==", index_before)):
            # Find the image name
            for x in self.images.items():
              if (str(x[1]['button']) == name):
                location = self.text.text.index(name)
                name = x[0]
                # Saving the deletion to the undo stack
                self.text.image_undo_stack.append(('delete', name, location))
      elif (event.keysym == "Delete"):
        # Check if the character after the cursor is an image
        index_after = self.text.text.index(tk.INSERT)
        for name in self.text.text.window_names():
          if (self.text.text.compare(name, "==", index_after)):
            # Find the image name
            for x in self.images.items():
              if (str(x[1]['button']) == name):
                location = self.text.text.index(name)
                name = x[0]
                # Saving the deletion to the undo stack
                self.text.image_undo_stack.append(('delete', name, location))
    else:
      '''
        Case for deletion of marked area
      '''
      start = self.text.text.index(tk.SEL_FIRST)
      end = self.text.text.index(tk.SEL_LAST)
      # Iterate through all windows in the text
      for name in self.text.text.window_names():
        if (self.text.text.compare(name, '>=', start) and self.text.text.compare(name, '<', end)):
          # Find the image name
          for x in self.images.items():
            if (str(x[1]['button']) == name):
              location = self.text.text.index(name)
              name = x[0]
              # Saving the deletion to the undo stack
              self.text.image_undo_stack.append(('delete', name, location))
    
  def delete_whole_word(self, event):
    self.text.text.edit_separator()
    # Delete entire word after the cursor
    if (event.keysym == "BackSpace"):
      if (self.text.text.get('insert-2c') == " "):
        while(self.text.text.get('insert-2c') == " "):
          self.text.text.delete('insert-1c', tk.INSERT)
      else:
        self.text.text.delete('insert-1c wordstart+1c', tk.INSERT)
    # Delete the entire word before the cursor
    elif (event.keysym == "Delete"):
      if (self.text.text.get('insert') == " "):
        while(self.text.text.get('insert') == " "):
          self.text.text.delete(tk.INSERT, 'insert+1c')
      else:
        self.text.text.delete(tk.INSERT, 'insert wordend')

  '''
  Fork in order to have the color recognize that embedded windows take up one char of space
  Text.get will not reflect this, so we manually input ' ' before getting the string
  We remove the ' ' again after te string has been aquired
  '''
  def _recolorize_main(self):
    "Evaluate text and apply colorizing tags."
    next = "1.0"
    while todo_tag_range := self.cdg.tag_nextrange("TODO", next):
      self.cdg.tag_remove("SYNC", todo_tag_range[0], todo_tag_range[1])
      sync_tag_range = self.cdg.tag_prevrange("SYNC", todo_tag_range[0])
      head = sync_tag_range[1] if sync_tag_range else "1.0"

      chars = ""
      next = head
      lines_to_get = 1
      ok = False
      while not ok:
        try:
          mark = next
          next = self.cdg.index(mark + "+%d lines linestart" %
                                    lines_to_get)
          lines_to_get = min(lines_to_get * 2, 100)
          ok = "SYNC" in self.cdg.tag_names(next + "-1c")
          # NEW CODE: We need to add an extra char to the input to the colorizer, since it does not recognize windows (images), but they do take up space
          images = [self.cdg.index(name) for name in self.cdg.window_names() if self.cdg.compare(self.cdg.index(name), '>', mark) and self.cdg.compare(self.cdg.index(name), '<', next)]
          [mark_line, mark_char] = mark.split('.')
          
          line = self.cdg.get(mark, next)
          line = line.split('\n')
          for index in images:
            [index_line, index_char] = index.split('.')
            line[int(index_line) - int(mark_line)] = line[int(index_line) - int(mark_line)][:int(index_char) - int(mark_char)] + ' ' + line[int(index_line) - int(mark_line)][int(index_char) - int(mark_char):]
          line = "\n".join(line)

          if not line:
            return
          for tag in self.cdg.tagdefs:
            self.cdg.tag_remove(tag, mark, next)
          chars += line
          self.cdg._add_tags_in_section(chars, head)
          if "SYNC" in self.cdg.tag_names(next + "-1c"):
            head = next
            chars = ""
          else:
            ok = False
          if not ok:
            # We're in an inconsistent state, and the call to
            # update may tell us to stop.  It may also change
            # the correct value for "next" (since this is a
            # line.col string, not a true mark).  So leave a
            # crumb telling the next invocation to resume here
            # in case update tells us to leave.
            self.cdg.tag_add("TODO", next)
          self.cdg.update_idletasks()
          if self.cdg.stop_colorizing:
            return
        except Exception as e:
          print(f"Recolorize error: {e}")
          return
      
  def paste_image(self):
    im = ImageGrab.grabclipboard()
    # grabclipboard returns None when clipboard is empty, or a list of file paths on some platforms
    if im is None or isinstance(im, list):
      print("No image to paste")
      return
    try:
      image_name = f'{time.time_ns()}.png'
      im.save(f'{self._path.parent}/{image_name}')
      image_file = Image.open(f'{self._path.parent}/{image_name}')
    except Exception as e:
      print(f"Could not save pasted image: {e}")
      return
    
    self.create_button_in_text(image_file, Path(image_file.filename), tk.INSERT, (im.width / 2, im.height / 2), 0.9)
    self.text.log_create_of_image(image_name, self.text.text.index(tk.INSERT))
    # Update syntax after paste
    self.check_syntax()
  
  def setPath(self, path):
    self._path = path

  def create_button_in_text(self, image_file: ImageFile.ImageFile, filepath: Path, location: str, click_location: tuple[float, float], conf: float):
    # Fuction for scoll event
    def scroll(event: tk.Event):
      if (event.delta == 120):
        self.text.text.yview_scroll(-2, 'units')
      else:
        self.text.text.yview_scroll(2, 'units')

    # If the image is a copy, make a copy of it
    if (filepath.name in self.images):
      # Make the copy
      image_copy = image_file.copy()
      filepath = Path(f'{self._path.parent}/{time.time_ns()}.png')
      # Save it at the right location
      image_copy.save(filepath)
      # Access the imagefile
      image_file = Image.open(filepath)
    
    # Create marked image
    mark_image = MarkImage(image_file=image_file, location=click_location)

    # Create button with image
    image_button = ttk.Button(self.text, image=mark_image.image)
    image_button.bind('<Double-Button-1>', lambda _: self.open_picture_edit(filepath.name))
    image_button.bind("<MouseWheel>", func=scroll)
    image_button.pack()

    # Create button in text 
    self.text.text.window_create(self.text.text.index(location), window=image_button, align='center', padx=1)
  

    # Save image information
    # If images are not stored, they will be incorrectly picked up by garbage collection
    self.images[filepath.name] = {'name': filepath.name, 'image': image_file, 'photo': mark_image, 'button': image_button, 'loc': click_location, 'conf': float(conf), 'path': filepath}

  # Log toplevel size
  def resize(self, event):
    if (event.widget == self.new_window):
      if (self.new_window.state() != 'zoomed'):
        self.gui.canvas_size = [event.width, event.height, event.x, event.y]
      
      self.gui.canvas_fullscreen = 1 if self.new_window.state() == 'zoomed' else 0

  def open_picture_edit(self, image_name: str):
    def validate_conf():
      inp = entry.get()
      try:
        value = float(inp)
      except ValueError:
        messagebox.showerror("Invalid input", "Confidence must be a number between 0 and 100")
        return
      check = inp.split('.')
      if len(check) < 3 and value >= 0.0 and value <= 100.0:
        self.images[image_name]['conf'] = value / 100.0
        self.canvas.image = self.images[image_name]
        self.text.text.edit_modified(True)

        if self.canvas.current_show == 'pic':
          self.canvas.show_picture()
        elif self.canvas.current_show == 'context':
          self.canvas.show_picture_in_context(self.info_area)
        elif self.canvas.current_show == 'matches':
          self.canvas.show_matches()

        #self.canvas.show_picture()
      else:
        messagebox.showerror("Invalid input", "Confidence must be between 0 and 100")

    self.new_window = tk.Toplevel(self)
    # sets the title of the
    # Toplevel widget
    self.new_window.title(image_name)
 
    # sets the geometry of toplevel
    self.new_window.geometry(f'{self.gui.canvas_size[0]}x{self.gui.canvas_size[1]}+{self.gui.canvas_size[2]}+{self.gui.canvas_size[3]}')
    self.new_window.state('zoomed' if self.gui.canvas_fullscreen else 'normal')
    self.new_window.focus()
    self.new_window.bind("<Configure>", self.resize)
    

    # Create confidence field
    # Create confidence bounderies (between 0 and 100)
    conf = tk.DoubleVar(self.new_window, value=self.images[image_name]['conf'] * 100)
    entry = tk.Entry(self.new_window, textvariable=conf)
    entry.pack()

    set_confidence = tk.Button(self.new_window, text='Set confidence', command=validate_conf)
    set_confidence.pack()

    # Information label
    self.info_area = tk.Label(self.new_window, text='')

    # Picture canvas
    self.canvas = PictureCanvas(self.new_window, background=self.background, text=self.text, image=self.images[image_name], image_name=image_name, toggle=self.screenshot_toggle)

    # Register this toplevel so Background.set_background can hide/restore it
    self.gui.open_toplevels.append(self.new_window)

    def _on_close():
      if self.new_window in self.gui.open_toplevels:
        self.gui.open_toplevels.remove(self.new_window)
      self.canvas._closeImages(self.new_window)

    # Override the protocol set inside PictureCanvas.__init__ with our wrapper
    self.new_window.protocol('WM_DELETE_WINDOW', _on_close)

    # Buttons
    button_frame_canvas = tk.Frame(self.new_window, highlightbackground="black", highlightthickness=1)
    button_frame_canvas.pack(side='top', fill='x')

    see_picture_button = ttk.Button(button_frame_canvas, text="See picture", command=self.canvas.show_picture, padding=10)
    see_picture_button.pack(side='left', fill='x')

    see_picture_context_button = ttk.Button(button_frame_canvas, text="Picture in context", command=lambda: self.canvas.show_picture_in_context(self.info_area), padding=10)
    see_picture_context_button.pack(side='left', fill='x')

    matches_button = ttk.Button(button_frame_canvas, text="See all matches", command=self.canvas.show_matches, padding=10)
    matches_button.pack(side='left', fill='x')

    def on_toggle_click():
      self.screenshot_toggle.set(not (self.screenshot_toggle.get()))
      if self.screenshot_toggle_button.config('relief')[-1] == 'sunken':
        self.screenshot_toggle_button.config(relief="raised")
      else:
        self.screenshot_toggle_button.config(relief="sunken")

    self.screenshot_toggle_button = tk.Button(button_frame_canvas, command=on_toggle_click, relief="sunken" if self.screenshot_toggle.get() else "raised", text="Take screenshot on click", width=20, padx=10)
    self.screenshot_toggle_button.pack(side='right', fill='x')
    
    # Pack info area
    self.info_area.pack()

    # Pack canvas
    self.canvas.pack(expand=True, fill=tk.BOTH)


  
