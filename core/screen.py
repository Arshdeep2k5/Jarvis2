"""
core/screen.py — Screen capture utility
"""

import base64
import io
from PIL import ImageGrab, Image

def capture(width: int = 1280, height: int = 720) -> str:
    """Take a screenshot and return base64 encoded PNG."""
    img = ImageGrab.grab()
    img = img.resize((width, height), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()
