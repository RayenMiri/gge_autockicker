import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Tuple, Optional
from datetime import datetime

try:
    from pynput.mouse import Controller, Button
    from pynput import mouse
    from pynput.keyboard import Listener as KeyboardListener, Key, KeyCode
except Exception as e:
    raise RuntimeError("pynput is required. Install with 'pip install pynput'.") from e

Coord = Tuple[int, int]


class AutoClickerGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Autoclicker – Ordered Left Clicks")
        self.root.geometry("600x520")

        self.mouse = Controller()
        self.is_running = False
        self.thread: Optional[threading.Thread] = None
        self.f7_pressed = False
        
        # Multiple coordinate sets to cycle through
        self.coord_sets = [
            [
                (616, 384),
                (616, 384),
                (729, 390),
                (1052, 696),
                (1312, 822),
                (1381, 925),
                (1162, 541),
                (1096, 770)
            ],
            [
                (1171, 375),
                (1171, 375),
                (1241, 390),
                (1052, 696),
                (1312, 822),
                (1381, 925),
                (1162, 541),
                (1096, 770)
            ],
            [
                (813, 697),
                (813, 697),
                (921, 710),
                (1052, 696),
                (1312, 822),
                (1381, 925),
                (1162, 541),
                (1096, 770)
            ],
            [
                (1050, 634),
                (1050, 634),
                (1113, 646),
                (921, 710),
                (1052, 696),
                (1312, 822),
                (1381, 925),
                (1162, 541),
                (1096, 770)
            ],
            [
                (855, 958),
                (920, 965),
                (1113, 646),
                (921, 710),
                (1052, 696),
                (1312, 822),
                (1381, 925),
                (1162, 541),
                (1096, 770)
            ]
        ]
        
        # Default to first set for display
        self.coords: List[Coord] = self.coord_sets[0].copy()
        self.current_coord_set_index = 0

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.hotkey_listener = KeyboardListener(on_press=self._on_hotkey)
        self.hotkey_listener.start()
        
    def _on_hotkey(self, key):
        if key == Key.f8 or (isinstance(key, KeyCode) and key.vk == 119):
            if self.is_running:
                self.root.after(0, self.stop)
        elif (hasattr(key, 'char') and key.char and key.char.lower() == 's'):
            if self.is_running:
                self.f7_pressed = True
                self.root.after(0, lambda: self._append_log("\n*** S pressed - Stopping main cycle and starting special sequence ***\n"))

    def _build_ui(self):
        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=10)

        ttk.Label(top, text="Interval (seconds):").pack(side="left")
        self.interval_var = tk.StringVar(value="0.49")
        self.interval_entry = ttk.Entry(top, textvariable=self.interval_var, width=8)
        self.interval_entry.pack(side="left", padx=(6, 14))

        self.loop_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="Loop", variable=self.loop_var).pack(side="left")

        phase_frame = ttk.LabelFrame(self.root, text="Phase Information")
        phase_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        phase_row1 = ttk.Frame(phase_frame)
        phase_row1.pack(fill="x", padx=5, pady=5)
        ttk.Label(phase_row1, text="Current Phase:").pack(side="left")
        self.phase_name_var = tk.StringVar(value="Idle")
        ttk.Label(phase_row1, textvariable=self.phase_name_var, foreground="green", font=("", 10, "bold")).pack(side="left", padx=(10, 0))
        
        phase_row2 = ttk.Frame(phase_frame)
        phase_row2.pack(fill="x", padx=5, pady=5)
        ttk.Label(phase_row2, text="Phase Time:").pack(side="left")
        self.phase_timer_var = tk.StringVar(value="0.0s / 2.0.0s")
        ttk.Label(phase_row2, textvariable=self.phase_timer_var, foreground="blue").pack(side="left", padx=(10, 0))
        
        phase_row3 = ttk.Frame(phase_frame)
        phase_row3.pack(fill="x", padx=5, pady=5)
        ttk.Label(phase_row3, text="Cycle:").pack(side="left")
        self.cycle_var = tk.StringVar(value="0")
        ttk.Label(phase_row3, textvariable=self.cycle_var, foreground="purple").pack(side="left", padx=(10, 0))

        list_frame = ttk.LabelFrame(self.root, text="Main Click Order (X, Y)")
        list_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.listbox = tk.Listbox(list_frame, height=8)
        self.listbox.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        sb.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=sb.set)
        
        for coord in self.coords:
            self.listbox.insert("end", f"{coord}")

        log_frame = ttk.LabelFrame(self.root, text="Click Log")
        log_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        self.log_text = tk.Text(log_frame, height=6, state="disabled", wrap="word")
        self.log_text.pack(side="left", fill="both", expand=True)
        log_sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        log_sb.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=log_sb.set)

        btns = ttk.Frame(self.root)
        btns.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(btns, text="Add Current Pos", command=self.add_current_position).pack(side="left")
        ttk.Button(btns, text="Remove Selected", command=self.remove_selected).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Up", command=self.move_up).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Down", command=self.move_down).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Clear", command=self.clear_list).pack(side="left", padx=(8, 0))

        run = ttk.Frame(self.root)
        run.pack(fill="x", padx=10, pady=(0, 10))

        self.start_btn = ttk.Button(run, text="Start", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(run, text="Stop", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Idle")
        ttk.Label(run, textvariable=self.status_var).pack(side="left", padx=(12, 0))

    def _log_click(self, x: int, y: int, prefix: str = ""):
        timestamp = datetime.now().strftime("%H:%M:%S")
        msg = f"[{timestamp}] {prefix}Left click at: ({x}, {y})\n"
        self.root.after(0, self._append_log, msg)
    
    def _append_log(self, msg: str):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    # ---- List management
    def add_current_position(self):
        pos = self.mouse.position
        x, y = int(pos[0]), int(pos[1])
        self.coords.append((x, y))
        self.listbox.insert("end", f"({x}, {y})")
        self.listbox.see("end")

    def remove_selected(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for idx in reversed(sel):
            self.listbox.delete(idx)
            del self.coords[idx]

    def move_up(self):
        sel = list(self.listbox.curselection())
        if len(sel) != 1:
            return
        i = sel[0]
        if i <= 0:
            return
        self.coords[i-1], self.coords[i] = self.coords[i], self.coords[i-1]
        item = self.listbox.get(i)
        self.listbox.delete(i)
        self.listbox.insert(i-1, item)
        self.listbox.selection_set(i-1)

    def move_down(self):
        sel = list(self.listbox.curselection())
        if len(sel) != 1:
            return
        i = sel[0]
        if i >= len(self.coords) - 1:
            return
        self.coords[i+1], self.coords[i] = self.coords[i], self.coords[i+1]
        item = self.listbox.get(i)
        self.listbox.delete(i)
        self.listbox.insert(i+1, item)
        self.listbox.selection_set(i+1)

    def clear_list(self):
        self.coords.clear()
        self.listbox.delete(0, "end")

    def start(self):
        if self.is_running:
            return
        if not self.coords:
            messagebox.showinfo("No coordinates", "Add at least one coordinate to click.")
            return
        try:
            interval = float(self.interval_var.get())
            if interval <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid interval", "Interval must be a positive number.")
            return

        self.is_running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_var.set("Running…")

        self.thread = threading.Thread(target=self._run_clicks, args=(interval, self.loop_var.get()), daemon=True)
        self.thread.start()

    def stop(self):
        if not self.is_running:
            return
        self.is_running = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status_var.set("Stopped")

    def _interruptible_sleep(self, duration: float) -> bool:
        t0 = time.perf_counter()
        while self.is_running and (time.perf_counter() - t0) < duration:
            time.sleep(0.02)
        return self.is_running

    def _update_phase_timer(self, elapsed: float, total: float):
        self.root.after(0, lambda: self.phase_timer_var.set(f"{elapsed:.1f}s / {total:.1f}s"))

    def _run_clicks(self, interval: float, loop: bool):
        try:
            cycle_count = 0
            while self.is_running:
                cycle_count += 1
                self.root.after(0, lambda c=cycle_count: self.cycle_var.set(str(c)))
                self.root.after(0, self._append_log, f"\n========== CYCLE {cycle_count} ==========\n")
                
                # Cycle through coordinate sets
                self.current_coord_set_index = (cycle_count - 1) % len(self.coord_sets)
                current_coords = self.coord_sets[self.current_coord_set_index]
                
                self.root.after(0, self._append_log, f"Using coordinate set #{self.current_coord_set_index + 1}\n")

                self.root.after(0, lambda: self.phase_name_var.set("ATTACKING"))
                self.root.after(0, lambda: self.status_var.set("Phase 1: Attacking - 16 hits"))
                self.root.after(0, self._append_log, "--- Phase 1: ATTACKING (16 hits) ---\n")

                phase_start = time.perf_counter()
                hit_count = 0
                
                for hit_num in range(1):
                    if not self.is_running:
                        break
                    
                    elapsed = time.perf_counter() - phase_start
                    self._update_phase_timer(elapsed, 0)
                    
                    hit_count += 1
                    self.root.after(0, lambda h=hit_count: self.status_var.set(f"Attacking - Hit #{h}/16"))

                    for (x, y) in current_coords:
                        if not self.is_running:
                            break
                        
                        self.mouse.position = (x, y)
                        time.sleep(0.02)
                        self.mouse.click(Button.left, 1)
                        self._log_click(x, y, f"[Attack Hit {hit_count}] ")
                        
                        if not self._interruptible_sleep(interval):
                            break
                if cycle_count % 16 == 0:
                    time.sleep(250.0)
                if not self.is_running:
                    break

                phase_elapsed = time.perf_counter() - phase_start
                self.root.after(0, self._append_log, f"Attacking phase completed: {hit_count} hits in {phase_elapsed:.1f} seconds\n")
                
                if not loop:
                    break
                
                self.root.after(0, self._append_log, f"========== CYCLE {cycle_count} COMPLETED ==========\n\n")
                
                # Wait 10 seconds after completing all coordinate sets
                if cycle_count % len(self.coord_sets) == 0:
                    self.root.after(0, self._append_log, f"All coordinate sets completed. Waiting 30 seconds before restarting...\n")
                    if not self._interruptible_sleep(30.0):
                        break
        finally:
            self.root.after(0, self.stop)
            self.root.after(0, lambda: self.phase_name_var.set("Stopped"))
            self.root.after(0, lambda: self.phase_timer_var.set("0.0s / 0.0s"))
            self.root.after(0, lambda: self.cycle_var.set("0"))

    def on_close(self):
        self.is_running = False
        try:
            if hasattr(self, "hotkey_listener") and self.hotkey_listener:
                self.hotkey_listener.stop()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = AutoClickerGUI(root)
    app.enable_skipping = False
    root.mainloop()


if __name__ == "__main__":
    main()