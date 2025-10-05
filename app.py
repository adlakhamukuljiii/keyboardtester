import os
import sys
import time
import threading
from datetime import datetime

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
except ImportError:
    print("Tkinter is required to run this app.")
    sys.exit(1)


class KeyLogger:
    """Consent-based key logger for a focused Tkinter window only."""

    def __init__(self, log_directory: str) -> None:
        self.log_directory = log_directory
        os.makedirs(self.log_directory, exist_ok=True)
        self._lock = threading.Lock()
        self._current_log_path = self._compute_log_path()
        self._bytes_written = 0
        self._rotate_limit_bytes = 512 * 1024  # 512 KB per file

    def _compute_log_path(self) -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        return os.path.join(self.log_directory, f"keys_{timestamp}.log")

    def _rotate_if_needed(self) -> None:
        if self._bytes_written >= self._rotate_limit_bytes:
            self._current_log_path = self._compute_log_path()
            self._bytes_written = 0

    def write_event(self, text: str) -> None:
        line = f"{datetime.now().isoformat()} \t {text}\n"
        encoded = line.encode("utf-8", errors="replace")
        with self._lock:
            self._rotate_if_needed()
            with open(self._current_log_path, "ab") as f:
                f.write(encoded)
            self._bytes_written += len(encoded)


class KeyboardTesterApp:
    def __init__(self, root: tk.Tk, logger: KeyLogger) -> None:
        self.root = root
        self.logger = logger
        self.is_active = True  # window focus status
        self._build_ui()
        self._bind_events()

    def _build_ui(self) -> None:
        self.root.title("Keyboard Tester (Focused Only)")
        self.root.geometry("700x400")

        wrapper = ttk.Frame(self.root, padding=12)
        wrapper.pack(fill=tk.BOTH, expand=True)

        title = ttk.Label(
            wrapper,
            text="Press keys while this window is focused. Events are logged to file.",
            font=("Segoe UI", 11, "bold"),
        )
        title.pack(anchor=tk.W, pady=(0, 8))

        self.status_var = tk.StringVar(value="Status: Focused")
        status = ttk.Label(wrapper, textvariable=self.status_var)
        status.pack(anchor=tk.W, pady=(0, 8))

        self.text_box = tk.Text(wrapper, height=12, wrap=tk.WORD)
        self.text_box.configure(state=tk.DISABLED)
        self.text_box.pack(fill=tk.BOTH, expand=True)

        btn_row = ttk.Frame(wrapper)
        btn_row.pack(fill=tk.X, pady=(8, 0))

        self.clear_btn = ttk.Button(btn_row, text="Clear", command=self._clear_output)
        self.clear_btn.pack(side=tk.LEFT)

        self.open_logs_btn = ttk.Button(btn_row, text="Open Logs Folder", command=self._open_logs_folder)
        self.open_logs_btn.pack(side=tk.LEFT, padx=(8, 0))

    def _bind_events(self) -> None:
        self.root.bind("<KeyPress>", self._on_key_press)
        self.root.bind("<KeyRelease>", self._on_key_release)
        self.root.bind("<FocusIn>", self._on_focus_in)
        self.root.bind("<FocusOut>", self._on_focus_out)

    def _append_line(self, text: str) -> None:
        self.text_box.configure(state=tk.NORMAL)
        self.text_box.insert(tk.END, text + "\n")
        self.text_box.see(tk.END)
        self.text_box.configure(state=tk.DISABLED)

    def _on_key_press(self, event: tk.Event) -> None:
        if not self.is_active:
            return
        key_sym = getattr(event, "keysym", "?")
        key_code = getattr(event, "keycode", "?")
        state = getattr(event, "state", 0)
        msg = f"PRESS  key={key_sym} code={key_code} state={state}"
        self._append_line(msg)
        self.logger.write_event(msg)

    def _on_key_release(self, event: tk.Event) -> None:
        if not self.is_active:
            return
        key_sym = getattr(event, "keysym", "?")
        key_code = getattr(event, "keycode", "?")
        state = getattr(event, "state", 0)
        msg = f"RELEASE key={key_sym} code={key_code} state={state}"
        self._append_line(msg)
        self.logger.write_event(msg)

    def _on_focus_in(self, _event: tk.Event) -> None:
        self.is_active = True
        self.status_var.set("Status: Focused")
        self.logger.write_event("WINDOW FOCUS IN")

    def _on_focus_out(self, _event: tk.Event) -> None:
        self.is_active = False
        self.status_var.set("Status: Not Focused")
        self.logger.write_event("WINDOW FOCUS OUT")

    def _clear_output(self) -> None:
        self.text_box.configure(state=tk.NORMAL)
        self.text_box.delete("1.0", tk.END)
        self.text_box.configure(state=tk.DISABLED)

    def _open_logs_folder(self) -> None:
        path = os.path.abspath(self.logger.log_directory)
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                os.system(f"open '{path}'")
            else:
                os.system(f"xdg-open '{path}'")
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder: {e}")


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    logs_dir = os.path.join(base_dir, "logs")
    logger = KeyLogger(log_directory=logs_dir)

    root = tk.Tk()
    app = KeyboardTesterApp(root, logger)
    root.mainloop()


if __name__ == "__main__":
    main()



