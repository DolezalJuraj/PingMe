import os
import re
import shutil
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox


def get_default_user() -> str:
    return os.environ.get("USERNAME") or os.environ.get("USER") or "*"


def send_msg(t: str, user: str, server: str | None = None) -> tuple[bool, str]:
    msg_exe = shutil.which("msg")
    if not msg_exe:
        return False, "Príkaz 'msg' nebol nájdený."

    target_user = (user or "*").strip()
    cmd = [msg_exe]
    if server:
        cmd.append(f"/server:{server.strip()}")
    cmd.extend([target_user, t])

    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="cp852",
        errors="replace",
        check=False,
        creationflags=subprocess.CREATE_NO_WINDOW,
        startupinfo=startupinfo,
    )

    if result.returncode != 0:
        err = (result.stderr or result.stdout).strip() or "Neznáma chyba msg."
        return False, f"msg ({result.returncode}): {err}"
    return True, ""


class PingMeApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PingMe")
        self.root.configure(bg="white")
        self.root.resizable(False, False)

        self.stop_event = threading.Event()
        self.worker_thread: threading.Thread | None = None
        self.current_process: subprocess.Popen | None = None

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg="white", padx=28, pady=20)
        outer.pack(fill="both", expand=True)

        tk.Label(
            outer,
            text="PingMe",
            font=("Arial", 32, "bold"),
            bg="white",
            fg="black",
        ).pack(pady=(0, 14))

        tk.Label(
            outer,
            text="Ping me if my latency falls below",
            font=("Arial", 13, "bold"),
            bg="white",
            fg="black",
        ).pack(pady=(0, 10))

        threshold_row = tk.Frame(outer, bg="white")
        threshold_row.pack(pady=(0, 12))

        self.threshold_var = tk.StringVar(value="100")
        self.window_var = tk.StringVar(value="60")

        entry_opts = {
            "width": 6,
            "font": ("Arial", 15, "bold"),
            "justify": "center",
            "bg": "white",
            "fg": "black",
            "relief": "solid",
            "bd": 2,
            "highlightthickness": 0,
        }

        self.threshold_entry = tk.Entry(threshold_row, textvariable=self.threshold_var, **entry_opts)
        self.threshold_entry.pack(side="left", ipady=8)

        tk.Label(
            threshold_row,
            text=" ms over ",
            font=("Arial", 13, "bold"),
            bg="white",
            fg="black",
        ).pack(side="left")

        self.window_entry = tk.Entry(threshold_row, textvariable=self.window_var, **entry_opts)
        self.window_entry.pack(side="left", ipady=8)

        tk.Label(
            threshold_row,
            text=" seconds",
            font=("Arial", 13, "bold"),
            bg="white",
            fg="black",
        ).pack(side="left")

        user_row = tk.Frame(outer, bg="white")
        user_row.pack(pady=(0, 18))

        tk.Label(
            user_row,
            text="Send msg to user:",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#333333",
        ).pack(side="left", padx=(0, 6))

        self.user_var = tk.StringVar(value=get_default_user())
        self.user_entry = tk.Entry(
            user_row,
            textvariable=self.user_var,
            width=14,
            font=("Arial", 10),
            bg="white",
            fg="black",
            relief="solid",
            bd=1,
        )
        self.user_entry.pack(side="left", padx=(0, 10))

        tk.Label(
            user_row,
            text="Server (opt.):",
            font=("Arial", 10),
            bg="white",
            fg="#333333",
        ).pack(side="left", padx=(0, 4))

        self.server_var = tk.StringVar(value="")
        self.server_entry = tk.Entry(
            user_row,
            textvariable=self.server_var,
            width=10,
            font=("Arial", 10),
            bg="white",
            fg="black",
            relief="solid",
            bd=1,
        )
        self.server_entry.pack(side="left")

        bottom_row = tk.Frame(outer, bg="white")
        bottom_row.pack(fill="x", pady=(4, 0))

        self.toggle_btn = tk.Button(
            bottom_row,
            text="Start",
            font=("Arial", 16, "bold"),
            bg="#7CFF7C",
            activebackground="#66E666",
            fg="black",
            relief="solid",
            bd=2,
            width=11,
            height=3,
            cursor="hand2",
            command=self.toggle_loop,
        )
        self.toggle_btn.pack(side="left", anchor="w")

        status_frame = tk.Frame(bottom_row, bg="white")
        status_frame.pack(side="right", anchor="center", padx=(18, 0))

        tk.Label(
            status_frame,
            text="Last latency\nmeasured:",
            font=("Arial", 13, "bold"),
            bg="white",
            fg="#444444",
            justify="center",
        ).pack()

        self.latency_var = tk.StringVar(value="250ms")
        tk.Label(
            status_frame,
            textvariable=self.latency_var,
            font=("Arial", 16, "bold"),
            bg="white",
            fg="black",
        ).pack(pady=(6, 0))

        self.status_var = tk.StringVar(value="Idle")
        tk.Label(
            outer,
            textvariable=self.status_var,
            font=("Arial", 9),
            bg="white",
            fg="#555555",
            wraplength=420,
            justify="left",
        ).pack(anchor="w", pady=(14, 0))

    def _set_running_ui(self, running: bool) -> None:
        state = "disabled" if running else "normal"
        for widget in (self.threshold_entry, self.window_entry, self.user_entry, self.server_entry):
            widget.configure(state=state)

        if running:
            self.toggle_btn.configure(
                text="Running",
                bg="#FFD166",
                activebackground="#F4C24D",
            )
        else:
            self.toggle_btn.configure(
                text="Start",
                bg="#7CFF7C",
                activebackground="#66E666",
            )

    def _set_status(self, text: str) -> None:
        self.root.after(0, lambda t=text: self.status_var.set(t))

    def _set_latency(self, ms: int) -> None:
        self.root.after(0, lambda val=ms: self.latency_var.set(f"{val}ms"))

    def toggle_loop(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            self.stop_loop()
            return

        try:
            threshold_ms = int(self.threshold_var.get().strip())
            window_sec = int(self.window_var.get().strip())
            if threshold_ms <= 0 or window_sec <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Neplatný vstup",
                "Zadaj kladné celé čísla pre latenciu (ms) aj časové okno (seconds).",
            )
            return

        user = self.user_var.get().strip() or "*"
        server = self.server_var.get().strip() or None

        self.stop_event.clear()
        self._set_running_ui(True)
        self._set_status("Starting ping...")

        self.worker_thread = threading.Thread(
            target=self._monitor_loop,
            args=(threshold_ms, window_sec, user, server),
            daemon=True,
        )
        self.worker_thread.start()

    def stop_loop(self) -> None:
        self.stop_event.set()
        self._kill_current_process()
        self.toggle_btn.configure(text="Stopping...", bg="#E0E0E0")
        self._set_status("Stopping...")

    def _kill_current_process(self) -> None:
        proc = self.current_process
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                proc.kill()

    def _monitor_loop(
        self,
        threshold_ms: int,
        window_sec: int,
        user: str,
        server: str | None,
    ) -> None:
        # Zachytí aj "time=12ms", "time<1ms" (pre <1ms berieme 0 alebo 1) aj slovenské "čas=12ms"
        time_pattern = re.compile(r"(?:time|čas)\s*([=<])\s*(\d+)\s*ms", re.IGNORECASE)

        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE

        try:
            while not self.stop_event.is_set():
                samples: list[int] = []
                deadline = time.monotonic() + window_sec

                self.current_process = subprocess.Popen(
                    ["ping", "-t", "1.1.1.1"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="cp852",
                    errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    startupinfo=startupinfo,
                )

                assert self.current_process.stdout is not None
                for line in self.current_process.stdout:
                    if self.stop_event.is_set():
                        break

                    match = time_pattern.search(line)
                    if match:
                        op, val_str = match.group(1), match.group(2)
                        val = 0 if op == "<" else int(val_str)
                        samples.append(val)
                        self._set_latency(val)
                        self._set_status(f"Sampling ({len(samples)} hits, last {val}ms)...")

                    if time.monotonic() >= deadline:
                        break

                self._kill_current_process()
                self.current_process = None

                if self.stop_event.is_set():
                    break

                if not samples:
                    self._set_status("No ping replies in window; retrying...")
                    continue

                avg = sum(samples) // len(samples)
                self._set_latency(avg)

                if avg < threshold_ms:
                    self._set_status(f"Matched ({avg}ms < {threshold_ms}ms). Sending msg...")
                    ok, err = send_msg(f"Done ({avg}ms)", user=user, server=server)
                    if ok:
                        self._set_status(f"Done ({avg}ms) — msg sent to {user}.")
                    else:
                        self._set_status(err)
                        self.root.after(0, lambda msg=err: messagebox.showwarning("msg upozornenie", msg))
                    self.stop_event.set()
                    break

                self._set_status(f"Avg {avg}ms >= {threshold_ms}ms ({len(samples)} samples). Next window...")
        finally:
            self._kill_current_process()
            self.current_process = None
            self.root.after(0, lambda: self._set_running_ui(False))
            if self.status_var.get() in ("Starting ping...", "Stopping..."):
                self._set_status("Stopped.")

    def on_close(self) -> None:
        self.stop_event.set()
        self._kill_current_process()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = PingMeApp(root)
    root.mainloop()