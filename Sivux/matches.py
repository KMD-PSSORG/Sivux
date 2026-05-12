
from PIL import Image, ImageFile
import numpy as np
import cv2
from Background import Background

class Matches:
  def __init__(self, image_file: ImageFile.ImageFile, confidence: float=0.9):
    self.image = image_file

    self.confidence = confidence

    self.loc_max = None
    self.max_image_file = None
    self.loc_all = []
    self.all_image_file = None
    self.max_confidence = None

  def update_matches(self, background: Background):
    if (background.image is None):
       return False
    
    # Remove previous images    
    self.loc_all = []
    self.loc_max = None
    
    color_b = cv2.imread(background.image.filename)
    b = cv2.imread(background.image.filename)
    lookup = cv2.imread(self.image.filename)
    w, h, _ = lookup.shape
    res = cv2.matchTemplate(b,lookup, cv2.TM_CCOEFF_NORMED)

    self.max_confidence = np.max(res)

    loc_m = np.nonzero(res == np.max(res))
    loc_a = np.nonzero(res >= self.confidence)

    # Only mark the best, if there where any over the treashold
    if len(loc_a[0]):
      for pt in zip(*loc_m[::-1], strict=False):
          cv2.rectangle(color_b, pt, (pt[0] + h, pt[1] + w), (0,0,255), 10)
          self.loc_max = pt
    
    cv2.imwrite(f'{background.temp_background_dict.name}/max.png', color_b)
    self.max_image_file = Image.open(f'{background.temp_background_dict.name}/max.png')

    for pt in zip(*loc_a[::-1], strict=False):
        cv2.rectangle(color_b, pt, (pt[0] + h, pt[1] + w), (0,0,255), 10)
        self.loc_all.append(pt)
    
    cv2.imwrite(f'{background.temp_background_dict.name}/all.png', color_b)
    self.all_image_file = Image.open(f'{background.temp_background_dict.name}/all.png')
    return True


