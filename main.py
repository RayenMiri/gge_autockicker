import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from typing import Optional, List, Tuple

try:
    from PIL import Image, ImageTk, ImageGrab
except Exception as e:  # Pillow is required for preview
    raise RuntimeError("Pillow (PIL) is required. Install with 'pip install pillow'.") from e

try:
    from pynput import mouse
except Exception as e:  # pynput is required for global mouse listening
    raise RuntimeError("pynput is required. Install with 'pip install pynput'.") from e


Click = Tuple[str, int, int]  # (timestamp, x, y)


class ScreenCaptureApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Click Tracker – Screen Preview")
        self.root.geometry("900x650")

        # State
        self.is_capturing: bool = False
        self.clicks: List[Click] = []
        self.listener: Optional[mouse.Listener] = None
        self.preview_job: Optional[str] = None

        # UI
        self._build_ui()

        # Close handling
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        # Controls
        controls = ttk.Frame(self.root)
        controls.pack(fill="x", padx=10, pady=8)

        self.start_btn = ttk.Button(controls, text="Start", command=self.start_capture)
        self.start_btn.pack(side="left")

        self.stop_btn = ttk.Button(controls, text="Stop", command=self.stop_capture, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))

        self.clear_btn = ttk.Button(controls, text="Clear", command=self.clear_clicks)
        self.clear_btn.pack(side="left", padx=(8, 0))

        self.save_btn = ttk.Button(controls, text="Save CSV", command=self.save_csv)
        self.save_btn.pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Status: Idle")
        ttk.Label(controls, textvariable=self.status_var).pack(side="left", padx=(16, 0))

        # Preview canvas
        self.canvas = tk.Canvas(self.root, bg="#111", height=420)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Clicks table
        table_frame = ttk.LabelFrame(self.root, text="Clicks")
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("time", "x", "y")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=8)
        self.tree.heading("time", text="Timestamp")
        self.tree.heading("x", text="X")
        self.tree.heading("y", text="Y")
        self.tree.column("time", width=170, anchor="w")
        self.tree.column("x", width=90, anchor="center")
        self.tree.column("y", width=90, anchor="center")
        self.tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)

    # --- Capture control
    def start_capture(self):
        if self.is_capturing:
            return
        self.is_capturing = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_var.set("Status: Capturing – left-click anywhere to log coords")

        # Start global mouse listener (non-blocking)
        self.listener = mouse.Listener(on_click=self._on_click)
        self.listener.start()

        # Start preview loop
        self.update_preview()
        self._schedule_preview()

    def stop_capture(self):
        if not self.is_capturing:
            return
        self.is_capturing = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status_var.set("Status: Idle")

        if self.listener is not None:
            try:
                self.listener.stop()
            finally:
                self.listener = None

        if self.preview_job is not None:
            try:
                self.root.after_cancel(self.preview_job)
            except Exception:
                pass
            self.preview_job = None

    def clear_clicks(self):
        self.clicks.clear()
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.update_preview()

    def save_csv(self):
        if not self.clicks:
            messagebox.showinfo("No Data", "There are no clicks to save.")
            return
        default_name = datetime.now().strftime("clicks-%Y%m%d-%H%M%S.csv")
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Save Click Log as CSV",
        )
        if not path:
            return
        try:
            import csv
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "X", "Y"])
                for ts, x, y in self.clicks:
                    writer.writerow([ts, x, y])
            messagebox.showinfo("Saved", f"Saved {len(self.clicks)} clicks to:\n{path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save CSV:\n{e}")

    # --- Mouse events
    def _on_click(self, x: int, y: int, button, pressed: bool):
        # Called on listener thread; marshal to Tk thread
        if pressed and str(button).endswith("left"):
            self.root.after(0, self._record_click, x, y)

    def _record_click(self, x: int, y: int):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.clicks.append((ts, int(x), int(y)))
        self.tree.insert("", "end", values=(ts, x, y))
        # Auto-scroll to bottom
        children = self.tree.get_children()
        if children:
            self.tree.see(children[-1])
        # Update status and also print to console for live logging
        self.status_var.set(f"Last: ({x}, {y}) at {ts}")
        print(f"[{ts}] Left click at: ({x}, {y})", flush=True)
        # Refresh preview to show marker immediately
        self.update_preview()

    # --- Preview
    def _schedule_preview(self):
        if self.is_capturing:
            self.preview_job = self.root.after(700, self._preview_loop)

    def _preview_loop(self):
        self.update_preview()
        self._schedule_preview()

    def update_preview(self):
        try:
            c_w = max(1, self.canvas.winfo_width())
            c_h = max(1, self.canvas.winfo_height())

            screenshot = ImageGrab.grab()
            src_w, src_h = screenshot.size

            # Resize to fit canvas, keeping aspect
            img = screenshot.copy()
            img.thumbnail((c_w, c_h), Image.Resampling.LANCZOS)

            # Draw markers after placing the image on canvas (we draw ovals as separate items)
            photo = ImageTk.PhotoImage(img)
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor="nw", image=photo)
            self.canvas.image = photo  # prevent GC

            # Map clicks to resized image space and draw last 12 markers
            dst_w, dst_h = img.size
            for ts, x, y in self.clicks[-12:]:
                rx = (x * dst_w) / src_w
                ry = (y * dst_h) / src_h
                r = 6
                self.canvas.create_oval(rx - r, ry - r, rx + r, ry + r,
                                        fill="#ff4d4d", outline="#881111", width=2)
        except Exception as e:
            # Soft-fail preview errors (e.g., locked desktop/UAC screen)
            self.canvas.delete("all")
            self.canvas.create_text(10, 10, anchor="nw", fill="#ddd",
                                    text=f"Preview error: {e}")

    # --- Shutdown
    def on_close(self):
        self.stop_capture()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ScreenCaptureApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
