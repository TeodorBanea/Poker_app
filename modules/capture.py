"""Screen capture and window finding."""

import base64
import io
import mss
import mss.tools
import win32gui

# Max dimension to send to the vision model — larger images are slow
_MAX_DIMENSION = 1280


def find_poker_window(title_substring: str) -> dict | None:
    """Find a visible window whose title contains the given substring.
    Returns a dict with hwnd, title, left, top, width, height — or None.
    """
    result = []

    def _enum_cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if title_substring.lower() in title.lower() and "poker advisor" not in title.lower():
            rect = win32gui.GetWindowRect(hwnd)
            result.append({
                "hwnd": hwnd,
                "title": title,
                "left": rect[0],
                "top": rect[1],
                "width": rect[2] - rect[0],
                "height": rect[3] - rect[1],
            })

    win32gui.EnumWindows(_enum_cb, None)
    return result[0] if result else None


def capture_window(win_info: dict) -> str:
    """Capture the given window region, resize if too large, return base64 PNG."""
    monitor = {
        "left": win_info["left"],
        "top": win_info["top"],
        "width": win_info["width"],
        "height": win_info["height"],
    }
    with mss.mss() as sct:
        img = sct.grab(monitor)
        png_bytes = mss.tools.to_png(img.rgb, img.size)

    # Resize if larger than _MAX_DIMENSION to speed up inference
    w, h = img.size
    if max(w, h) > _MAX_DIMENSION:
        from PIL import Image
        pil_img = Image.open(io.BytesIO(png_bytes))
        pil_img.thumbnail((_MAX_DIMENSION, _MAX_DIMENSION), Image.LANCZOS)
        buf = io.BytesIO()
        pil_img.save(buf, format="PNG")
        png_bytes = buf.getvalue()

    return base64.b64encode(png_bytes).decode("utf-8")
