import tkinter as tk
from tkinter import messagebox

class SearchField(tk.Frame):
  def __init__(self, parent: tk.Frame, text: tk.Text, autocomplete_is_active: callable):
    super().__init__(parent, relief='raised', bd=2)
    self.text = text
    self.text.tag_raise(tk.SEL)
    self.parent = parent
    self.autocomplete_is_active = autocomplete_is_active
    self.active = False
    self.searching = None
    self.current_tag = 0
    self.current_searched_end = '1.0'
    self.case_sensitive = False

    self.search_var = tk.StringVar()
    self.search_entry = tk.Entry(self, textvariable=self.search_var)
    self.search_entry.pack(side=tk.RIGHT)
    self.search_button = tk.Button(self, text="Search", command=self.search_text)
    self.search_button.pack(side=tk.RIGHT)
    self.parent.bind('<Configure>', self.move)
    self.search_entry.bind('<Return>', lambda _: self.search_text())
    self.bind_all('<Escape>', lambda _: self.end_search())
    self.search_entry.bind('<Control-f>', lambda _: self.activate())

    self.text.bind('<KeyRelease>', lambda _: self.redo_search_if_active())
    self.search_entry.bind('<KeyRelease>', lambda _: self.serach_term_is_changed())
  
    self.caps_button = tk.Button(self, text="Aa", command=self.toggle_case_sensitive)
    self.caps_button.pack(side=tk.RIGHT)
  
  def isSearching(self):
    return self.searching is not None
  
  def toggle_case_sensitive(self):
    self.case_sensitive = not self.case_sensitive
    self.caps_button.config(relief=tk.SUNKEN if self.case_sensitive else tk.RAISED)
    # Optionally, redo the search if active
    if self.searching:
        self.search_text()

  def redo_search_if_active(self):
    if self.searching:
      self.mark_text(self.search_var.get())

  # End search if search field is changed
  def serach_term_is_changed(self):
    local_search_term = self.search_var.get()
    if (self.searching is not None and self.searching != local_search_term):
      self.text.tag_remove('search', '1.0', 'end')
      self.searching = None

  def end_search(self):
    if (not self.searching):
      self.place_forget()
    elif (self.autocomplete_is_active()):
      pass
    else:
      self.text.tag_remove('search', '1.0', 'end')
      self.searching = None
  
  def move(self, _):
    if (self.active):
      self.place_forget()
      self.place(x=self.parent.winfo_width() - 15, y=0, anchor=tk.NE)

  def activate(self):
    if self.active:
      self.place_forget()
    else:
      current_marked_work = self.text.get(tk.SEL_FIRST, tk.SEL_LAST) if self.text.tag_ranges(tk.SEL) else ""
      self.search_var.set(current_marked_work)
      self.place(x=self.parent.winfo_width() - 15, y=0, anchor=tk.NE)
      if (current_marked_work == ""):
        self.search_entry.focus()
      else:
        self.search_text()

    self.active = not self.active
     
  def search_text(self):
    # Get the search term
    search_term = self.search_var.get()
    
    if not search_term:
        messagebox.showinfo("Search", "Please enter a search term")
        return

    # Redo search
    if self.searching is None or self.searching != search_term or self.current_searched_end != self.text.index('end'):
      # Remove previous search results
      self.text.tag_remove('search', '1.0', 'end')

      self.mark_text(search_term)
      self.searching = search_term
      all_tags = self.text.tag_ranges('search')
      self.tags = [(all_tags[(i*2)], all_tags[(i*2)+1]) for i in range(int(len(all_tags) / 2))]
      self.current_tag = 0
      for (index, tag) in enumerate(self.tags):
        if (self.text.compare(tag[1], '>=', self.text.index(tk.INSERT))):
          self.current_tag = index
          break
      self.current_searched_end = self.text.index('end')
      self.find_next()
    else:
      self.find_next()

  def find_next(self):
    index = self.current_tag

    self.text.mark_set(tk.INSERT, self.text.index(self.tags[index][0]))

    # Select the found text
    self.text.tag_remove(tk.SEL, '1.0', tk.END)
    self.text.tag_add(tk.SEL, self.text.index(self.tags[index][0]), f'{self.text.index(self.tags[index][0])}+{len(self.searching)}c')

    self.text.see(tk.INSERT)
    self.current_tag = index+1 if len(self.tags) > index + 1 else 0
    
  def mark_text(self, search_term):
    self.text.tag_remove('search', '1.0', 'end')
    start = '1.0'
    while True:
      # Search for the term from 'start' to the end
      pos = self.text.search(search_term, start, stopindex='end', nocase=not self.case_sensitive)

      if not pos:
          break

      # Define the end character based on where the match was found
      end = f"{pos}+{len(search_term)}c"
      
      # Highlight the found term
      self.text.tag_add('search', pos, end)

      # Move the start position for the next search
      start = end

    # Configure the tag to display the match with a yellow background
    self.text.tag_config('search', background='lightblue')