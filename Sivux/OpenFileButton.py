import tkinter as tk

class OpenFileButton(tk.Frame):
  def __init__(self, parent, name: tk.StringVar, open_func, close_func):
    super().__init__(parent, relief='raised', bd=2)
    self.name: tk.StringVar = name
    self.open_func = open_func
    self.close_func = close_func
    tk.Button(self, command=open_func, borderwidth=0, textvariable=self.name).pack(side='left')
    tk.Button(self, text='x', command=close_func, borderwidth=0).pack(side='left')
  
  def set_unsaved(self):
    index = self.name.get().find('*')
    if (index == -1):
      name = self.name.get() + '*'
      self.name.set(name)

  def set_saved(self):
    index = self.name.get().find('*')
    if (index != -1):
      self.name.set(self.name.get()[:-1])
  
  def set_name(self, new_name):
    self.name.set(new_name)
