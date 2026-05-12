from PIL import ImageTk, ImageDraw, ImageFile

class MarkImage(ImageTk.PhotoImage):
  def __init__(self, image_file: ImageFile.ImageFile, location: tuple[float, float] = None):
    ImageTk.PhotoImage.__init__(self, image_file)
    self.image_file = image_file
    self.location = location
    self.size = image_file.size
    if (location is not None):
      self._draw_mark()
    self.image = ImageTk.PhotoImage(self.image_file)
    self.filename = self.image_file.filename

  def _draw_mark(self):
    draw = ImageDraw.Draw(self.image_file)
    draw.circle(self.location, 3, fill=(200,0,0))

  def resize(self, size):
    return ImageTk.PhotoImage(self.image_file.resize(size))
