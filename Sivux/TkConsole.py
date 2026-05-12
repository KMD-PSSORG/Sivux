import tkinter as tk
import customtkinter as CTK
import sys
import subprocess


class ConsoleRedirector:
    def __init__(self, widget):
        self.widget = widget

    def write(self, text):
        self.widget.insert(tk.END, text)
        self.widget.see(tk.END) # Auto-scroll to the bottom

    def flush(self):
        pass


class TkConsole(CTK.CTkFrame):
  def __init__(self, parent):
    CTK.CTkFrame.__init__(self, parent)
    self.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)

    # Create a scrolled text widget for displaying the console output
    self.console_text = CTK.CTkTextbox(self, wrap=tk.WORD)
    self.console_text.pack(anchor="center", fill=tk.BOTH, expand=True, pady=10, padx=10) #Anchor the console box to the middle of the screen and add some padding
    self.console_text.configure(scrollbar_button_color="", scrollbar_button_hover_color="") #Make scroll-bar invisible

  def clear(self):
    self.console_text.delete('1.0', tk.END)

  def run_script(self, filepath):
    # Clear console
    self.clear()

    # Run script
    process = None
    redirector = ConsoleRedirector(self.console_text)
    old_stdout, old_stderr = sys.stdout, sys.stderr

    try:
      process = subprocess.Popen(
        [sys.executable, str(filepath)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # Merge stderr into stdout to avoid deadlocks
        text=True,
      )

      # Redirect stdout and stderr to the console widget
      sys.stdout = redirector
      sys.stderr = redirector

      # Capture and display the output (stdout and stderr interleaved in order)
      for line in process.stdout:
        print(line, end="")

      process.wait()

    except KeyboardInterrupt:
      print("Interrupted")
      if process is not None:
        process.terminate()
    except Exception as e:
      print(f"Error running script: {e}")
    finally:
      # Restore stdout and stderr
      sys.stdout = old_stdout
      sys.stderr = old_stderr
      if process is not None and process.poll() is None:
        process.terminate()