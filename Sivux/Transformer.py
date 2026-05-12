import re, os, traceback
import tkinter as tk
from MainWidget import MainWidget
import functools
from PIL import Image
from Exceptions import UnknownImageFormatException, ButtonCreateException, CouldNotFindImageException
from pathlib import Path

class Transformer:
  def __init__(self):
    print()

  def code_to_text(self, code: list[str], text_widget: MainWidget, position=tk.END, path: Path=None, original_path: Path=None):
    for line in code:
      # Parts will divide a line into "before image name", "after image name"...
      # ["\'`] accept all legal string indeicator
      parts = re.split(r'["\'`][\/0-å\- ]+.png["\'`](?:,*\s*\([\s|\d|\.|,|-]*\))?', line)
      # If there are multiple images in one line, they are all found here
      # Images are detected as up to 4 groups (image name, a floating point, 0.\d, a number, a number)
      images = re.finditer(r'(["\'`][\/0-å\- ]+.png["\'`])\s*(?:,*\s*\(\s*(0\.(?=\d+)\d*|1.0)?\s*,*\s*(\d+|-\d)?\s*,*\s*(\d+|-\d)?\))?', line)
      
      for i, image_info in enumerate(images):
        # Divide the image info into (img_name, coord, coord)
        # There may not be any coords provided, in that case set them to 0,0 on the image
        image_groups = list(image_info.groups())
        try:
          if (image_groups[0] is None):
            raise UnknownImageFormatException(f"Image in unknown format{line}")
      
          # Insert the text that come before the image
          text_widget.text.text.insert(position, parts[i])
        
          # If there is an original path the text has been pasted from another file, and images should be copied from this path
          if (original_path):
            original_image = Image.open(f'{original_path.parent}/{image_groups[0][1:-1]}').copy()
            original_image.save(f'{path.parent}/{image_groups[0][1:-1]}')

        
          self._insert_image(image_groups=image_groups, text_widget=text_widget, position=position, path=path)
        except ButtonCreateException as e:
          print("Could not create button, ", e)
          traceback.print_tb(e.__traceback__)
          # Insert image info as text
          text_widget.text.text.insert(position, f'{image_groups[0]}, {image_groups[1]}, {image_groups[2]}, {image_groups[3]}')
        except CouldNotFindImageException as e:
          print("Could not find image, ", e)
          traceback.print_tb(e.__traceback__)
           # Insert image info as text
          text_widget.text.text.insert(position, f'{image_groups[0]}, {image_groups[1]}, {image_groups[2]}, {image_groups[3]}')
        except (Exception) as e:
          print("Could not insert image, ", e)
          traceback.print_tb(e.__traceback__)
          # Insert image info as text
          text_widget.text.text.insert(position, f'{image_groups[0]}')

      text_widget.text.text.insert(position, parts[-1])

    return text_widget

  def _insert_image(self, image_groups: tuple[4], text_widget: MainWidget, position: tuple[2], path: Path):
    if (os.path.isfile(f'{path.parent}/{image_groups[0][1:-1]}')):
      image_path = Path(f'{path.parent}/{image_groups[0][1:-1]}')
    elif (os.path.isfile(image_groups[0][1:-1])):
      image_path = Path(image_groups[0][1:-1])
    else:
      raise CouldNotFindImageException(f"{path}/{image_groups[0][1:-1]} or {image_groups[0][1:-1]} not in directory")
    
    im = Image.open(image_path)
    if (image_groups[1] is None): image_groups[1] = 0.9
    if (image_groups[2] is None): image_groups[2] = im.width / 2
    if (image_groups[3] is None): image_groups[3] = im.height / 2

    text_widget.create_button_in_text(im, image_path, position, (int(image_groups[2]), int(image_groups[3])), image_groups[1])

  def text_to_code(self, text_widget: MainWidget, start='1.0', end=tk.END):
    # Get all the text in the textfield
    code = text_widget.text.text.get('1.0', tk.END)
    code_lines = code.splitlines()

    # First remove all deleted images from the list
    image_list = list(filter(lambda x: str(x[1]['button']) in [button for button in text_widget.text.text.window_names()], list(text_widget.images.items())))

    # Order image dict to have the last images setin first, as to not disturb indexing with added text
    image_list = sorted(image_list, key=lambda x: (-float(text_widget.text.text.index(x[1]['button']).split('.')[0]), -float(text_widget.text.text.index(x[1]['button']).split('.')[1])))

    # For all images, ignore the ones that where deleted (not in text_widget.text.window_names() anymore)
    for (image_name, d) in image_list:
      if str(d['button']) not in [button for button in text_widget.text.text.window_names()]:
        continue
      # Find the index of the button/picture. The index is of format 'line.index'
      # 'Index' is 0 index and 'line' is 1 index
      [line, index] = [int(x) for x in text_widget.text.text.index(d['button']).split('.')]
      # Count how many other images are on the line... a window in the widget will take up one col, but it will not reflect in "code"
      c = functools.reduce(lambda acc, x: acc + 1 if int(text_widget.text.text.index(x[1]['button']).split('.')[0]) == line and int(text_widget.text.text.index(x[1]['button']).split('.')[1]) < index else acc, image_list, 0)
      new_line = list(code_lines[line - 1])
      new_line.insert(index - c, '"{0}", ({1}, {2}, {3})'.format(image_name, d['conf'], d['loc'][0], d['loc'][1]))
      code_lines[line - 1] = ''.join(new_line)
    
    # Remove lines not marked
    if start != '1.0' or text_widget.text.text.index(end) != text_widget.text.text.index(tk.END):
      import_pattern = re.compile(r'(from|import) ([\d|\w|.]*) ?(from|import)?')
      all_imports = [line for line in code_lines if import_pattern.match(line)]

      sys_path_pattern = re.compile(r'sys\.path.append\([\'|"][^)]+[\'|"]\)')
      all_sys_paths = [line for line in code_lines if sys_path_pattern.match(line)]

      start_index = [int(x) for x in start.split('.')]
      end_index = [int(x) for x in text_widget.text.text.index(end).split('.')]
      code_lines = code_lines[start_index[0] - 1 : end_index[0]]

      spaces = functools.reduce(lambda acc, x: min(len(x) - len(x.strip()), acc), code_lines, 100)
      code_lines[1:] = [line[spaces:] for line in code_lines[1:]]

      # If there are pictures in the last line, their name length should be added to the end index
      image_len_and_endpos_last = [(code_lines[-1].index(part.group()), len(part.group()) - 1) for part in re.finditer(r'["\'`][\/0-å\- ]+.png["\'`](?:,*\s*\([\s|\d|\.|,|-]*\))?', code_lines[-1])]
      to_add = 0
      for (start, img_len) in image_len_and_endpos_last:
        if (start - to_add < end_index[1]):
          to_add += img_len
      # Only include the spaces if the last line is not also the first line
      if (len(code_lines) != 1):
        to_add -= spaces
      new_end_line = list(code_lines[-1])[:end_index[1] + to_add]
      code_lines[-1] = ''.join(new_end_line)

      # Fix the start after the end to avoid issues with removed startchars before removing endchars
      # The first line should be subject to the same checks as the last line
      image_len_and_endpos_start = [(code_lines[0].index(part.group()), len(part.group()) - 1) for part in re.finditer(r'["\'`][\/0-å\- ]+.png["\'`](?:,*\s*\([\s|\d|\.|,|-]*\))?', code_lines[0])]
      to_add = 0
      for (start, img_len) in image_len_and_endpos_start:
        if (start - to_add < start_index[1]):
          to_add += img_len

      new_start_line = list(code_lines[0])[start_index[1] + to_add:]
      code_lines[0] = ''.join(new_start_line).strip()
      return all_imports + all_sys_paths +  code_lines
      
    return code_lines