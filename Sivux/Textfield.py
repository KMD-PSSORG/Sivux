import tkinter as tk
from tkinter import ttk
from SearchField import SearchField
import re
from AutoComplete import AutoComplete

class Textfield(tk.Frame):
  def __init__(self, parent):
    super().__init__(parent)
    self.indent_strings = [':']
    self.outdent_strings = ['pass', 'break', 'continue', 'exit', 'return']
    self.font_size = 12

    self.text_scrollbar_y = ttk.Scrollbar(self)
    self.text_scrollbar_y.pack(side="right", fill=tk.Y)
    self.text_scrollbar_x = ttk.Scrollbar(self, orient="horizontal")
    self.text_scrollbar_x.pack(side="bottom", fill=tk.X)

    self.text = tk.Text(self, undo=True, autoseparators=True, maxundo=-1, yscrollcommand=self.update_scroll, xscrollcommand=self.text_scrollbar_x.set, wrap="none", font=("Courier New", self.font_size))
    self.status_bar_string = tk.StringVar(self, "")
    self.status_bar = tk.Label(self, textvariable=self.status_bar_string, bd=1, relief=tk.SUNKEN, anchor=tk.W)
    self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    self.linenumber_bar = tk.Canvas(self, highlightthickness=0, width=10)
    self.linenumber_bar.pack(side=tk.LEFT, fill=tk.Y)
    
    self.text.pack(fill=tk.BOTH, side=tk.RIGHT, expand=True)
    self.search = SearchField(self, self.text, self.autocomplete_is_active)

    self.auto_complete = AutoComplete(parent, self.text)
    self.suggestion_window = None
    self.suggestion_listbox = None
    self.current_prefix = ""

    self.image_undo_stack = []
    self.text.bind('<Control-z>', self.undo)
    self.text.bind('<Control-y>', self.redo)

    self.text.bind('<Tab>', lambda _: self.marked_tab())
    self.text.bind('<Shift-Tab>', lambda _: self.marked_shift_tab())
    self.text.bind('<Return>', self.enter)
    self.text.bind('<KeyPress-Down>', self.move_selection_down)
    self.text.bind('<KeyPress-Up>', self.move_selection_up)
    self.text.bind("<Control-MouseWheel>", self.zoom)

    self.text.bind('<ButtonRelease>', self.update_status_bar, add='+')
    self.text.bind('<KeyRelease>', self.update_status_bar, add='+')

    self.text.bind('<KeyRelease>', self.update_linenumber_bar, add='+')
    self.text.bind('<KeyRelease>', self.handle_autocomplete, add='+')
    self.text.bind('<Button-1>', lambda _: self.hide_suggestions(), add='+')

    self.text.bind('<Control-f>', lambda _: self.search.activate())

    
    self.text_scrollbar_y.config(command=self.text.yview)
    self.text_scrollbar_x.config(command=self.text.xview)

  def autocomplete_is_active(self):
    return self.suggestion_listbox is not None
  
  def handle_autocomplete(self, event):
    #self.auto_complete.fetch_all_imports()
    if event.keysym in ("Escape", "Left", "Right", "Up", "Down", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R"):
      if event.keysym == "Escape":
        if self.suggestion_listbox:
          self.hide_suggestions()
        # If searching close search field
        elif self.search.isSearching():
          self.search.end_search()
        return "break"
      return
      
    self.auto_complete.update_words()
    cursor_index = self.text.index(tk.INSERT)
    line_start_index = f"{cursor_index.split('.')[0]}.0"
    current_line = self.text.get(line_start_index, cursor_index)
    last_word_match = re.search(r'([\w\.]+)$', current_line)

    if last_word_match:
      self.current_prefix = last_word_match.group(1)
      suggestions = self.auto_complete.get_suggestions(self.current_prefix)
      if suggestions:
        self.show_suggestions(suggestions)
      else:
        self.current_prefix = ""
        self.hide_suggestions()
    else:
      self.current_prefix = ""
      self.hide_suggestions()  
      

  def show_suggestions(self, suggestions):
    self.hide_suggestions()
    if not suggestions:
        return

    bbox = self.text.bbox(tk.INSERT)
    if not bbox:
        return
    x, y, width, height = bbox
    x += self.text.winfo_rootx()
    y += self.text.winfo_rooty() + height

    self.suggestion_window = tk.Toplevel(self)
    self.suggestion_window.wm_overrideredirect(True)
    self.suggestion_window.lift()
    self.suggestion_window.geometry(f"+{x}+{y}")

    self.suggestion_listbox = tk.Listbox(
        self.suggestion_window, 
        height=min(8, len(suggestions)), 
        selectbackground="blue",
        selectforeground="white",
        activestyle="dotbox"
    )
    for word in suggestions:
        self.suggestion_listbox.insert(tk.END, word)
    self.suggestion_listbox.pack()

    # Auto-select the first suggestion
    self.suggestion_listbox.selection_set(0)
    self.suggestion_listbox.activate(0)

    
  
  def move_selection_up(self, event):
    if self.suggestion_listbox:
      cur = self.suggestion_listbox.curselection()
      if cur:
        idx = cur[0]
        if idx > 0:
          self.suggestion_listbox.selection_clear(0, tk.END)
          self.suggestion_listbox.selection_set(idx - 1)
          self.suggestion_listbox.activate(idx - 1)
          self.suggestion_listbox.see(idx - 1)
        else:
          # If at the start or nothing is selected, select the last item
          self.suggestion_listbox.selection_clear(0, tk.END)
          self.suggestion_listbox.selection_set(self.suggestion_listbox.size() - 1)
          self.suggestion_listbox.activate(self.suggestion_listbox.size() - 1)
          self.suggestion_listbox.see(self.suggestion_listbox.size() - 1)
      return "break"

  def move_selection_down(self, event):
    if self.suggestion_listbox:
      cur = self.suggestion_listbox.curselection()
      if cur:
        idx = cur[0]
        if idx < self.suggestion_listbox.size() - 1:
          self.suggestion_listbox.selection_clear(0, tk.END)
          self.suggestion_listbox.selection_set(idx + 1)
          self.suggestion_listbox.activate(idx + 1)
          self.suggestion_listbox.see(idx + 1)  # Auto scroll
        else:
          # If at the end or nothing is selected, select the first item
          self.suggestion_listbox.selection_clear(0, tk.END)
          self.suggestion_listbox.selection_set(0)
          self.suggestion_listbox.activate(0)
          self.suggestion_listbox.see(0)  # Auto scroll
      return "break"
    
  def hide_suggestions(self):
    if self.suggestion_window:
        self.suggestion_window.destroy()
        self.suggestion_window = None
        self.suggestion_listbox = None
  
  def insert_suggestion(self, event=None):
    if self.suggestion_listbox:
      selection = self.suggestion_listbox.curselection()
      if selection:
        word = self.suggestion_listbox.get(selection[0])
        # Replace the current word with the suggestion
        cursor_index = self.text.index(tk.INSERT)
        self.text.delete(f"{cursor_index}-{len(self.current_prefix)}c", cursor_index)
        self.text.insert(tk.INSERT, word)
      self.hide_suggestions()

  def zoom(self, event):
    if event.delta > 0:
      self.font_size += 1
    else:
      self.font_size -= 1
    self.text.configure(font=("Courier New", self.font_size))
    return "break"

  def update_scroll(self, first, last, type=None):     
      self.text.yview_moveto(first)
      self.text_scrollbar_y.set(first, last)

      # Update linenumber
      self.update_linenumber_bar()

  def enter(self, _):
    # If we are showing suggestions, insert the selected one
    if self.suggestion_listbox:
      self.insert_suggestion()
      return "break"
    
    self.text.edit_separator()
    last_char = str(self.text.get(f'{tk.INSERT}-1c'))
    if (last_char == ')'):
      index = 2
      start_par = last_char
      # Find start parentence
      while start_par != '(' and self.text.index(f'{tk.INSERT}-{index}c wordstart') != '1.0':
        start_par = str(self.text.get(f'{tk.INSERT}-{index}c wordstart'))
        index += 1

      last_word = str(self.text.get(f'{tk.INSERT}-{index}c wordstart', f'{tk.INSERT}-{index-1}c'))
    else:
      last_word = str(self.text.get(f'{tk.INSERT}-1c wordstart', tk.INSERT))

    current_line = self.text.get('insert linestart', tk.INSERT)
    n_spaces = len(current_line) - len(current_line.lstrip())
    self.text.insert(tk.INSERT, '\n')
    self.text.insert(tk.INSERT, "".join([' ' for _ in range(n_spaces)]))

    if (last_char in self.indent_strings or re.search(':#', current_line.replace(" ", ""))):
      self.tab(tk.INSERT)
    elif(last_word in self.outdent_strings):
      self.shift_tab(tk.INSERT)
    
    return "break"

  def tab(self, position):
    if (self.text.tag_ranges(tk.SEL)):
      position = self.text.index(f'{position} linestart')
     
    current_line = self.text.get(f'{position} linestart', f'{position} lineend')
    
    missing_spaces = 4 - ((len(current_line) - len(current_line.lstrip())) % 4)
    
    for _ in range(missing_spaces):
      self.text.insert(position, ' ')
    
  
  def marked_tab(self):
    # If we are showing suggestions, insert the selected one
    if self.suggestion_listbox:
      self.insert_suggestion()
      return "break"
    
    self.text.edit_separator()
    position_first = tk.SEL_FIRST if self.text.tag_ranges(tk.SEL) else tk.INSERT
    position_last = tk.SEL_LAST if self.text.tag_ranges(tk.SEL) else tk.INSERT

    start_line = int(self.text.index(position_first).split('.')[0])
    end_line = int(self.text.index(position_last).split('.')[0])

    for i in range((end_line - start_line) + 1):
      self.tab(f'{position_first}+{i} lines')
    
    return "break"

  def shift_tab(self, position):
    position = self.text.index(f'{position} linestart')
    current_line = self.text.get(f'{position}', f'{position} lineend')
    
    excess_spaces = ((len(current_line) - len(current_line.lstrip())) % 4)
    if (not excess_spaces and (len(current_line) - len(current_line.lstrip()))):
      self.text.delete(position, f'{position}+4c')
    elif (len(current_line) - len(current_line.lstrip())):
      for _ in range(excess_spaces):
        self.text.delete(position)    

  def marked_shift_tab(self):
    self.text.edit_separator()
    position_first = tk.SEL_FIRST if self.text.tag_ranges(tk.SEL) else tk.INSERT
    position_last = tk.SEL_LAST if self.text.tag_ranges(tk.SEL) else tk.INSERT

    start_line = int(self.text.index(position_first).split('.')[0])
    end_line = int(self.text.index(position_last).split('.')[0])

    for i in range((end_line - start_line) + 1):
      self.shift_tab(f'{position_first}+{i} lines')
    
    return "break"

  def undo(self, _):
    # Check if there was an image in the area to undo
    if self.text.edit("canundo"):
      self.text.edit_undo()
    return "break"

  def redo(self, _):
    if self.text.edit("canredo"):
      self.text.edit_redo()
    return "break"
    
  def update_status_bar(self, event=None):
    line, column = map(int, self.text.index(tk.INSERT).split('.'))
    char_count = len(self.text.get("1.0", tk.END)) - 1
    self.status_bar_string.set(f"Ln {line}, Col {column}, Chars {char_count}")
    self.text.see(tk.INSERT)
    

  def update_linenumber_bar(self, event=None): 
    self.linenumber_bar.delete('all')
    i = self.text.index("@0,0")
    while True :
      dline= self.text.dlineinfo(i)
      
      if dline is None: break
      
      y = dline[1]
      linenum = str(i).split(".")[0]
      self.linenumber_bar.create_text(2, y, anchor="nw", text=linenum, fill="#606366")
      i = self.text.index("%s+1line" % i)
      largest_number = linenum
    width = len(largest_number) * 10
    self.linenumber_bar.config(width=width)

  def log_create_of_image(self, image_name: str, index: str):
    # Track the creation for undo
    self.image_undo_stack.append(('create_image', image_name, index))