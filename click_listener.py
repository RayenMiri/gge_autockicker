import argparse
import os
import sys
import time
from datetime import datetime
from typing import Optional

try:
    from pynput import mouse
except ImportError:
    print("Missing dependency: pynput. Install with 'pip install pynput' or see README.")
    sys.exit(1)

try:
    from PIL import ImageGrab
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S.%f")[:-3]


def save_screenshot(out_dir: str) -> Optional[str]:
    if not PIL_AVAILABLE:
        return None
    try:
        img = ImageGrab.grab()
        fname = f"shot-{timestamp()}.png"
        fpath = os.path.join(out_dir, fname)
        img.save(fpath)
        return fpath
    except Exception:
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Listen for left mouse clicks and print X,Y coordinates live. Optionally save a screenshot on each click.")
    parser.add_argument("--save", action="store_true", help="Save a full-screen screenshot on each left click")
    parser.add_argument("--out", default="shots", help="Output folder for screenshots (default: shots)")
    args = parser.parse_args()

    if args.save and not PIL_AVAILABLE:
        print("Warning: Pillow not available; screenshot saving is disabled. Install 'pillow' to enable.")

    if args.save:
        ensure_dir(args.out)

    print("Listening for left mouse clicks. Press Ctrl+C to exit.\n")

    def on_click(x, y, button, pressed):
        # We only care about the press event of the left button
        if pressed and str(button).endswith("left"):
            ts = time.strftime("%H:%M:%S")
            msg = f"[{ts}] Left click at: ({x}, {y})"
            if args.save and PIL_AVAILABLE:
                saved = save_screenshot(args.out)
                if saved:
                    msg += f"  -> saved: {saved}"
                else:
                    msg += "  -> screenshot failed"
            print(msg, flush=True)

    # Use a listener context so Ctrl+C stops cleanly
    try:
        with mouse.Listener(on_click=on_click) as listener:
            listener.join()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
