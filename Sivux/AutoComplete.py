import tkinter as tk
import re, inspect

class AutoComplete(tk.Frame):
  def __init__(self, parent: tk.Tk, text: tk.Text):
    super().__init__(parent)
    self.text = text
    self.parent = parent
    self.all_functions = set()
    self.known_imported_functions = []
    self.known_words = set()

  def update_words(self):
    content = self.text.get("1.0", tk.END)
    delimiter = [',', ':', '#', '(']  # or any string you want to split at
    words = re.split(r'\s+|' + '|'.join(map(re.escape, delimiter)), content)
    cleaned_words = [re.sub(r'[^\w]', '', word) for word in words if re.sub(r'[^\w]', '', word)]
    removing_numbers = [word for word in cleaned_words if not word.isdigit()]
    removing_numbers.extend(self.all_functions)
    self.known_words = set(removing_numbers)

  
  def get_suggestions(self, prefix: str) -> list:
    # If there is a dot, we can consider imported functions
    if '.' in prefix:
      module_name, func_prefix = prefix.rsplit('.', 1)
      for mod, functions in self.known_imported_functions:
        if mod == module_name:
          return [f"{module_name}.{func}" for func in functions if func.startswith(func_prefix) and func != func_prefix]
      return []
    return [word for word in self.known_words if word.startswith(prefix) and word != prefix]
  
  def fetch_all_imports(self):
    content = self.text.get("1.0", tk.END)
    # Find import statements
    # Divided into two types: 'import module' and 'from module import *'
    # When we import with '*', we need to get all functions from that module
    # All other cases of import we just note the module name and later check functions from that module
    import_statements = re.findall(r'^import\b\s+((?!as\b)[\w, ]+)', content, re.MULTILINE)
    import_from_statements = re.findall(r'from\s+(\w+|.+)\s+import\s+\*', content)
    imported_modules = set()
    # Handle both import and import as statements
    for imp in import_statements:
      if (',' in imp):
        # multiple imports
        for single_imp in imp.split(','):
          imported_modules.add((self.import_module(single_imp.strip()), single_imp.strip()))
      elif ('as' in imp):
        # import with alias
        parts = imp.split('as')
        module_name = parts[0].strip()
        alias_name = parts[1].strip()
        imported_modules.add((self.import_module(module_name), alias_name))
      else:
        # Single import
        imported_modules.add((self.import_module(imp), imp))
    # Now handle 'from module import *' statements
    for imp in import_from_statements:
      # Get the module
      mod = self.import_module(imp)
      if mod.__name__ == 'SivuxEngine':
        # Special case for SivuxEngine to get all functions from __init__.py
        self.all_functions.update(mod.__all__)
      for func in mod.__dict__.values():
        if inspect.isfunction(func) and inspect.getmodule(func).__name__.split('.')[0] == mod.__name__:
          self.all_functions.add(func.__name__)
        elif isinstance(func, list):
          for f in func:
            self.all_functions.add(f)
    for module in imported_modules:
      mod = module[0]
      if (mod is None):
        print("Module not found:", module[1])
        continue
      alias_name = module[1]
      functions = [func.__name__ for func in mod.__dict__.values() if inspect.isfunction(func) and inspect.getmodule(func) == mod]
      # Get variable names: not a function, not a class, not a module, not private (starts with _)
      variables = [
          name for name, obj in mod.__dict__.items()
          if not inspect.isfunction(obj)
          and not inspect.isclass(obj)
          and not inspect.ismodule(obj)
          and not name.startswith('_')
      ]
      self.known_imported_functions.append((alias_name, functions + variables))
    # Remove everything that looks like a path
    self.all_functions = {func for func in self.all_functions if not re.match(r'^[a-zA-Z]:\\', func)}
    
  def import_module(self, module_name: str):
    try:
      mod = __import__(module_name)
      return mod
    except ImportError:
      pass