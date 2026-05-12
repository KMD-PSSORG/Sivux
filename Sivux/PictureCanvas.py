import tkinter as tk
from PIL import Image
from markImage import MarkImage
from matches import Matches
from Textfield import Textfield
from Background import Background

class PictureCanvas(tk.Canvas):
  def __init__(self, parent: tk.Toplevel, background: Background, text: Textfield, image: dict, image_name: str, toggle: tk.BooleanVar):
    tk.Canvas.__init__(self, parent)   
    self.canvas = None
    # Reference to elements created on the canvas
    self.rectangle = None
    self.canvas_image_ref = None

    self.background = background
    self.text = text
    self.image = image
    self.image_on_canvas = image['photo']
    self.image_name = image_name

    self.screenshot_toggle = toggle
    
    self.resized_image = None
    self.zoom_scale = 1
    self.delta = 1.1
    self.current_show = 'pic'
    
    self._set_image(image['photo'], image_name)
    self.matches = Matches(image['image'], image['conf'])
    parent.protocol('WM_DELETE_WINDOW', func=lambda: self._closeImages(parent))

  def _closeImages(self, parent: tk.Toplevel):
    if (self.matches.max_image_file): 
      self.matches.all_image_file.close()
      self.matches.max_image_file.close()
    parent.destroy()
  
  def _clear_canvas(self, w: int, h: int):
    if (self.canvas is None):
      self.canvas = tk.Canvas(self, width=w, height=h)
      self.canvas.bind('<Control-MouseWheel>', lambda event: self._zoom(event))
      self.canvas.bind('<ButtonPress-1>', self.__move_from)  
      self.canvas.bind('<B1-Motion>',     self.__move_to)
    else:
      self.canvas.delete('all')
      self.canvas.moveto('all', 0, 0)

  def _create_and_bind(self, image_w: int, image_h: int, rect: tuple, bind_func):
    self.canvas_image_ref = self.canvas.create_image(int(image_w / 2), int(image_h / 2), image=self.resized_image, anchor=tk.CENTER, tag='full_img')
  
    self.rectangle = self.canvas.create_rectangle(rect[0], rect[1], rect[2], rect[3])
    
    self.canvas.tag_bind(self.canvas_image_ref, '<Button-2>', bind_func)
    self.canvas.tag_bind(self.canvas_image_ref, '<Button-3>', bind_func)
    self.canvas.pack(fill=tk.BOTH, side=tk.LEFT, expand=True)

  def _set_unclickable_picture(self, image_file):
    self.image_on_canvas = MarkImage(image_file)

    w, h = self.image_on_canvas.size

    # Set zoom to have background fit in window
    ratio = min(self.winfo_width() / w, self.winfo_height() / h)
    n = 0

    # Find the amount of times the image should be zoomed
    while (ratio < 1):
      n += 1
      ratio *= self.delta

    w *= self.zoom_scale
    h *= self.zoom_scale

    self._clear_canvas(w, h)
    
    self.resized_image = self.image_on_canvas.resize((int(w), int(h)))

    self.canvas_image_ref = self.canvas.create_image(int(w / 2), int(h / 2), image=self.resized_image, anchor=tk.CENTER, tag='full_img')
    self.canvas.pack(fill=tk.BOTH, side=tk.LEFT, expand=True)

    # Zoom the required amount of times
    for _ in range(n):
      self.canvas.event_generate('<Control-MouseWheel>', x=0, y=0, delta=-120)
  
  def _set_background_image(self, matches: Matches, loc, image_name, image_click_callback):
    image = MarkImage(self.image['image'], loc)
    if (matches.loc_max is None):
      self.canvas.xview_moveto(0)
      self.canvas.yview_moveto(0)
      self._clear_canvas(500, 500)
      self.canvas.create_text(250, 250, text="No matches on the background")
    else:     
      w, h = image.size
      w_full, h_full = matches.max_image_file.size

      # Set zoom to have background fit in window
      ratio = min(self.winfo_width() / w_full, self.winfo_height() / h_full)
      n = 0

      # Find the amount of times the image should be zoomed
      while (ratio < 1):
        n += 1
        ratio *= self.delta

      w *= self.zoom_scale
      h *= self.zoom_scale      
      w_full *= self.zoom_scale
      h_full *= self.zoom_scale

      self._clear_canvas(w_full, h_full)
      
      m_x, m_y = matches.loc_max
      x, y = loc
      self.image_on_canvas = MarkImage(matches.max_image_file, (m_x + x, m_y + y))
      
      self._create_and_bind(w_full, h_full, (m_x, m_y, int(m_x + w), int(m_y + h)), lambda e: image_click_callback(e, image_name, self.canvas_image_ref, matches.loc_max))

      # Zoom the required amount of times
      for _ in range(n):
        self.canvas.event_generate('<Control-MouseWheel>', x=0, y=0, delta=-120)
      
  def _set_image(self, image, image_name):
    self.image_on_canvas = image
    self.image_name = image_name
    w, h = self.image_on_canvas.size
    w *= self.zoom_scale
    h *= self.zoom_scale

    self._clear_canvas(w, h)

    self.resized_image = image.resize((int(w), int(h)))
    
    self._create_and_bind(w, h, (0, 0, int(w), int(h)), lambda e: self._set_image_click_location(e, self.canvas_image_ref))

  def _zoom(self, event):
    x = self.canvas.canvasx(event.x)
    y = self.canvas.canvasy(event.y)
    if (event.delta > 0):
      self.canvas.scale("all", x, y, self.delta, self.delta)
      self.zoom_scale = self.zoom_scale * self.delta
    elif (event.delta < 0):
      self.canvas.scale("all", x, y, 1 / self.delta, 1 / self.delta)
      self.zoom_scale = self.zoom_scale / self.delta

    w, h = self.image_on_canvas.size
    self.resized_image = self.image_on_canvas.resize((int(w * self.zoom_scale), int(h * self.zoom_scale)))
    self.canvas.itemconfig(self.canvas_image_ref, image=self.resized_image)

  def __move_from(self, event):
    """ Remember previous coordinates for scrolling with the mouse """
    self.canvas.scan_mark(event.x, event.y)

  def __move_to(self, event):
    """ Drag (move) canvas to the new position """
    self.canvas.scan_dragto(event.x, event.y, gain=1)

  def _set_full_image_click_location(self, event, image_name, image_ref, match_offset = None):
    if (match_offset is None):
      self._set_image_click_location(event, image_ref)

    im = self.image
    coords = self.canvas.coords(self.rectangle)
    loc = (int((self.canvas.canvasx(event.x) - coords[0])  / self.zoom_scale), int((self.canvas.canvasy(event.y) - coords[1]) / self.zoom_scale))
    im['loc'] = loc

    image_file = Image.open(self.image['path'])
    mark_image = MarkImage(image_file=image_file, location=loc)

    im['photo'] = mark_image
    im['image'] = image_file

    image_button = im['button']
    image_button.configure(image=mark_image.image)

    full_image = Image.open(f'{self.background.temp_background_dict.name}/max.png')
    full_mark_image = MarkImage(image_file=full_image, location=(loc[0] + match_offset[0], loc[1] + match_offset[1]))

    w, h = full_mark_image.size
    self.resized_image = full_mark_image.resize((int(w * self.zoom_scale), int(h * self.zoom_scale)))
    self.image_on_canvas = full_mark_image
    self.canvas.itemconfig(image_ref, image=self.resized_image)

  def _set_image_click_location(self, event, image_ref, _ = None):
    im = self.image
    coords = self.canvas.coords(self.rectangle)
    loc = (int((self.canvas.canvasx(event.x) - coords[0])  / self.zoom_scale), int((self.canvas.canvasy(event.y) - coords[1]) / self.zoom_scale))
    im['loc'] = loc

    # Create a fresh instance to remove previous draw
    image_file = Image.open(self.image['path'])
    mark_image = MarkImage(image_file=image_file, location=loc)
    im['photo'] = mark_image
    im['image'] = image_file

    image_button = im['button']
    
    image_button.configure(image=mark_image.image)
    
    w, h = mark_image.size
    self.resized_image = mark_image.resize((int(w * self.zoom_scale), int(h * self.zoom_scale)))
    self.canvas.itemconfig(image_ref, image=self.resized_image)
    self.text.text.edit_modified(True)

  def show_picture(self):
    self.zoom_scale = 1
    self.canvas.xview_moveto(0)
    self.canvas.yview_moveto(0)
    self._set_image(self.image['photo'], image_name=self.image_name)
    self.current_show = 'pic'

  def show_matches(self):
    self.zoom_scale = 1
    self.canvas.xview_moveto(0)
    self.canvas.yview_moveto(0)
    if self.screenshot_toggle.get() or self.background.image is None:
      self.background.set_background()

    self.matches.confidence = self.image['conf']
    success = self.matches.update_matches(self.background)
    
    if success:
      self._set_unclickable_picture(self.matches.all_image_file)
    else:
      self._clear_canvas(500, 500)
      self.canvas.create_text(0, 0, text="No background selected")
    self.current_show = 'matches'

  def show_picture_in_context(self, info_area: tk.Label):
    self.zoom_scale = 1
    self.canvas.xview_moveto(0)
    self.canvas.yview_moveto(0)
    if self.screenshot_toggle.get() or self.background.image is None:
      self.background.set_background()
      
    self.matches.confidence = self.image['conf']
    success = self.matches.update_matches(self.background)

    if success:
      self._set_background_image(self.matches, self.image['loc'], image_name=self.image_name, image_click_callback=self._set_full_image_click_location)
      info_area.config(text=f"Max confidence: {self.matches.max_confidence}")
    else:
      self.canvas.xview_moveto(0)
      self.canvas.yview_moveto(0)
      self._clear_canvas(500, 500)
      self.create_text(250, 250, text="No background selected", anchor=tk.CENTER)
    
    self.current_show = 'context'
  